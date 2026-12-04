#!/usr/bin/env python3
"""Join every planned shard, validate raw evidence and enforce the complete browser gate with an intentionally empty accepted set."""
import argparse
import json
import math
import pathlib
import shutil

import browser_parts as parts
import browser_suite as suite
from ci_evidence import artifact_identity, digest, require_same_artifact
from checkpoint_contract import require_checkpoint_counts


def join_reports(inputs, output, root=suite.ROOT, expected_identity=None, *, selected=None):
    manifest = json.loads((root / 'tests/baselines/browser-suite.json').read_text())
    plan_path = root / 'tests/baselines/browser-shards.json'
    plan = json.loads(plan_path.read_text())
    assignments = suite.shard_assignments(plan, manifest)
    if selected is not None:
        import os
        assert 'CI' not in os.environ, 'Subset joins are local diagnostics only'
        assert selected and selected <= set(manifest['suites'])
        assignments = parts.select(assignments, selected)
        manifest = {**manifest, 'suites': [test for test in manifest['suites'] if test in selected],
                    'expected': dict(passed=len(selected), failed=0, total=len(selected)),
                    'knownDefects': {test: known for test, known in manifest['knownDefects'].items()
                                     if test in selected}}
    paths = sorted(inputs.glob('browser-suite-*/browser-suite/browser-results.json'))
    reports = [json.loads(p.read_text()) for p in paths]
    require_same_artifact(reports, expected_identity or artifact_identity(root))
    assert len(reports) == len(assignments), 'Missing or duplicate shard reports'
    assert {r['shard'] for r in reports} == set(assignments), 'Wrong shard identities'
    planned_seconds = {shard['name']: shard['estimatedWallTimeSeconds'] for shard in plan['shards']}
    entries, split_entries = {}, {}
    for path, part in zip(paths, reports):
        assert part['executionComplete'] is True, 'Shard did not finish'
        assert part['shardPlanSha256'] == digest(plan_path), 'Different shard plan'
        actual_seconds = part['wallTimeSeconds']
        expected_seconds = planned_seconds[part['shard']]
        if selected is None and actual_seconds > 1.25 * expected_seconds:
            print(f"[browser-join] Warning: {part['shard']} ran for {actual_seconds:.2f}s "
                  f"against {expected_seconds:.2f}s planned (>25% over).")
        assert [e.get('entryPoint', e['test']) for e in part['suites']] == assignments[part['shard']], 'Shard coverage/order differs'
        for entry in part['suites']:
            test = entry['test']
            entry_point = entry.get('entryPoint', test)
            assert parts.suite_path(entry_point) == test
            spec = parts.spec(plan, entry_point)
            assert entry_point not in entries and entry_point not in split_entries, 'Duplicate entry point: ' + entry_point
            assert type(entry['exitCode']) is int
            assert type(entry['processExitCode']) is int
            assert math.isfinite(entry['wallTimeSeconds']) and entry['wallTimeSeconds'] >= 0
            assert entry['testSha256'] == digest(root / test), 'Different test source: ' + test
            raw = path.parent / parts.artifact_folder(entry_point) / 'run.log'
            log = raw.read_text()
            counts = suite.checkpoint_evidence(log, test, manifest.get('checkpointCounts', {}), spec)
            assert entry['checkpointCounts'] == counts['actual'], 'Recorded checkpoint counts differ from raw log: ' + test
            assert entry['checkpointEvidence'] == counts, 'Recorded checkpoint evidence differs from raw log: ' + test
            assert entry['exitCode'] == (entry['processExitCode'] or (0 if counts['passed'] else 1)), 'Incorrect suite outcome: ' + test
            details = suite.failure_details(raw.read_text(), test, (root / test).read_text())
            for key, value in details.items():
                assert entry[key] == value, 'Raw failure details differ: ' + test + '/' + key
            known = test in manifest['knownDefects'] and suite.matches_known_defect({**entry, **details}, manifest['knownDefects'][test])
            assert entry['knownDefect'] == known, 'Incorrect known-defect classification: ' + test
            dest = output / parts.artifact_folder(entry_point)
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(raw, dest / 'run.log')
            verified = {**entry, 'rawLog': str(dest / 'run.log'), 'rawFailureIndependentlyVerified': True}
            if spec:
                expected_sections = parts.completed_sections(log, spec['sections'], successful=entry['processExitCode'] == 0)
                assert entry.get('sections') == expected_sections and 'sectionError' not in entry, entry_point
                split_entries[entry_point] = verified
            else:
                entries[test] = verified
    for test in manifest['suites']:
        if test in plan.get('parts', {}):
            joined = [split_entries[key] for part in plan['parts'][test]
                      if (key := f'{test}#{part}') in split_entries]
            assert len(joined) == len(plan['parts'][test]), ('Missing parts', test)
            entries[test] = combine_parts(joined, test, output, manifest)
    assert set(entries) == set(manifest['suites']), 'Aggregate suite coverage differs'
    report = {'artifactIdentity': reports[0]['artifactIdentity'],
              'sourceAppSha256': reports[0]['artifactIdentity']['appSha256'],
              'ciRunUrl': reports[0]['artifactIdentity']['ciRunUrl'],
              'expected': manifest['expected'], 'suites': [entries[t] for t in manifest['suites']],
              'executionComplete': True, 'shardCount': len(reports), 'allExecutedOnce': True,
              'method': 'Every planned suite once; raw logs and source/run identity checked before aggregate acceptance.',
              'shardWallTimeSeconds': {r['shard']: r['wallTimeSeconds'] for r in reports},
              'suiteWallTimeSecondsTotal': round(sum(e['wallTimeSeconds'] for e in entries.values()), 2)}
    suite.finish_report(report, manifest)
    if selected is not None:
        report['diagnostic'] = True
    output.mkdir(parents=True, exist_ok=True)
    (output / 'browser-results.json').write_text(json.dumps(report, indent=2) + '\n')
    print(f"[browser-join] {report['passed']} passing / {report['failed']} failing / {report['total']}; "
          f"accepted workflows: {report['expectedFailingWorkflows']}")
    return report


def combine_parts(entries, test, output, manifest):
    log = '\n'.join(pathlib.Path(entry['rawLog']).read_text() for entry in entries)
    counts = require_checkpoint_counts(log, test, manifest.get('checkpointCounts', {}))
    exit_code = next((entry['exitCode'] for entry in entries if entry['exitCode']), 0)
    folder = output / pathlib.Path(test).stem
    folder.mkdir(parents=True, exist_ok=True)
    raw = folder / 'run.log'
    raw.write_text(log)
    seconds = round(sum(entry['wallTimeSeconds'] for entry in entries), 2)
    return {'test': test, 'exitCode': exit_code, 'knownDefect': False,
            'processExitCode': next((entry['processExitCode'] for entry in entries if entry['processExitCode']), 0),
            'checkpointCounts': counts['actual'], 'checkpointEvidence': counts,
            'testSha256': entries[0]['testSha256'], 'wallTimeSeconds': seconds, 'seconds': seconds,
            'parts': entries, 'rawLog': str(raw), 'rawFailureIndependentlyVerified': True,
            **suite.failure_details(log, test)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=pathlib.Path, required=True)
    parser.add_argument('--output', type=pathlib.Path, default=suite.ROOT / 'out/test-artifacts/browser-suite')
    args = parser.parse_args()
    return 0 if join_reports(args.input, args.output)['matchesAcceptedBaseline'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
