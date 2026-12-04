#!/usr/bin/env python3
"""Refresh the browser shard schedule from verified green CI artifacts."""

import argparse
import json
import math
from pathlib import Path
from statistics import median
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/e2e'))
from browser_suite import shard_assignments

BASELINES = ROOT / 'tests/baselines'
SMOKE = 'tests/e2e/smoke.py'
REPOSITORY = 'evangelistalab/vibemol'
RUN_URL = f'https://github.com/{REPOSITORY}/actions/runs/'
ALLOCATION = 'First-fit decreasing by median suite or part duration; ties use the entry point. ' \
             'Target is at least 600 seconds and at least the longest indivisible entry point. Smoke runs alone.'


def load(path):
    return json.loads(path.read_text())


def write(path, value):
    path.write_text(json.dumps(value, indent=2) + '\n')


def source_runs(directory, runs, manifest):
    """Read each worker result and verify coverage against its aggregate acceptance."""
    evidence = []
    expected = set(manifest['suites'])
    for run in runs:
        folder = directory / str(run)
        aggregate = load(folder / 'browser-results/browser-results.json')
        assert aggregate['allExecutedOnce'] and aggregate['executionComplete'], run
        assert aggregate['matchesAcceptedBaseline'] and not aggregate['actualFailingWorkflows'], run
        assert {k: aggregate[k] for k in ('passed', 'failed', 'total')} == manifest['expected'], run
        identity = aggregate['artifactIdentity']
        assert identity['ciRunUrl'] == RUN_URL + str(run) and identity['ciRunAttempt'] == '1', run
        reports = [load(p) for p in sorted(folder.glob('browser-suite-*/browser-suite/browser-results.json'))]
        assert len(reports) == aggregate['shardCount'], run
        assert len({r['shard'] for r in reports}) == len(reports), run
        measurements, suite_totals = {}, {}
        for report in reports:
            assert report['executionComplete'] and report['artifactIdentity'] == identity, report['shard']
            for item in report['suites']:
                key = item.get('entryPoint', item['test'])
                elapsed = item['wallTimeSeconds']
                assert key not in measurements and item['exitCode'] == 0, (run, item)
                assert type(elapsed) in (int, float) and math.isfinite(elapsed) and elapsed > 0, item
                measurements[key] = elapsed
                suite_totals[item['test']] = suite_totals.get(item['test'], 0) + elapsed
        totals = {item['test']: item['wallTimeSeconds'] for item in aggregate['suites']}
        assert set(totals) == set(suite_totals) == expected, run
        assert all(math.isclose(totals[k], v, abs_tol=0.011, rel_tol=0)
                   for k, v in suite_totals.items()), run
        evidence.append(({'runId': run, 'sourceCommit': identity['commit'], 'sourceTree': identity['tree']},
                         {**totals, **measurements}))
    return evidence


def pack(seconds, limit):
    """Increase the target as needed to stay within the workflow's runner budget."""
    target = max(600, max(seconds.values()))
    ordered = sorted((entry for entry in seconds if entry != SMOKE), key=lambda e: (-seconds[e], e))
    while True:
        bins = []
        for entry in ordered:
            chosen = next((entries for entries in bins
                           if sum(seconds[e] for e in entries) + seconds[entry] <= target), None)
            if chosen is None:
                bins.append([entry])
            else:
                chosen.append(entry)
        if len(bins) + 1 <= limit:
            return target, [[SMOKE], *bins]
        target += 1


def refresh(plan, manifest, evidence, commit, max_shards, profiles=None):
    profiles = profiles or {}
    by_suite = plan.get('parts', {})
    entries = [entry for suite in manifest['suites'] for entry in
               ([f'{suite}#{part}' for part in by_suite[suite]] if suite in by_suite else [suite])]
    recorded = {}
    for entry in entries:
        whole = entry.split('#')[0]
        actual = [measurements[entry] for _, measurements in evidence if entry in measurements]
        if actual:
            recorded[entry] = {'wallTimeSeconds': round(median(actual), 2), 'samples': len(actual)}
        else:
            totals = [measurements[whole] for _, measurements in evidence]
            profile = profiles[whole]
            expected_parts = {f'{whole}#{part}' for part in by_suite[whole]}
            assert set(profile) == expected_parts and all(math.isfinite(v) and v > 0 for v in profile.values())
            estimate = median(totals) * profile[entry] / sum(profile.values())
            recorded[entry] = {'wallTimeSeconds': round(estimate, 2), 'samples': 0,
                               'profileWallTimeSeconds': profile[entry]}
    seconds = {name: item['wallTimeSeconds'] for name, item in recorded.items()}
    target, bins = pack(seconds, max_shards)
    allocation = {'sourceCommit': commit, 'sourceRuns': [row for row, _ in evidence], 'allocation': ALLOCATION,
                  'maxBrowserShards': max_shards, 'targetSeconds': target}
    timings = {**allocation, 'suites': [{'test': entry, **recorded[entry]} for entry in entries]}
    shards = [{'name': 'smoke' if i == 0 else f'balanced-{i}', 'suites': tests,
               'estimatedWallTimeSeconds': round(sum(seconds[t] for t in tests), 2)}
              for i, tests in enumerate(bins)]
    refreshed = {'timings': 'tests/baselines/browser-suite-timings.json', **allocation,
                 'parts': by_suite, 'shards': shards}
    shard_assignments(refreshed, manifest)
    return timings, refreshed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--runs', type=int, nargs='+', required=True)
    parser.add_argument('--artifacts', type=Path, help='Use downloaded artifacts under per-run directories.')
    parser.add_argument('--max-shards', type=int, default=12)
    parser.add_argument('--profile', type=Path, help='Local measured part durations for runs predating the split.')
    args = parser.parse_args()
    if len(set(args.runs)) != len(args.runs) or args.max_shards < 2:
        parser.error('Use unique run IDs and at least two shards.')
    manifest = load(BASELINES / 'browser-suite.json')
    plan_path = BASELINES / 'browser-shards.json'
    with tempfile.TemporaryDirectory(prefix='vibemol-shard-refresh-') as scratch:
        directory = args.artifacts or Path(scratch)
        if args.artifacts is None:
            for run in args.runs:
                status = json.loads(subprocess.check_output(
                    ['gh', 'run', 'view', str(run), '--repo', REPOSITORY, '--json', 'status,conclusion,attempt'],
                    text=True,
                ))
                assert status == {'status': 'completed', 'conclusion': 'success', 'attempt': 1}, (run, status)
                subprocess.run(['gh', 'run', 'download', str(run), '--repo', REPOSITORY, '--dir', str(directory / str(run)),
                                '--pattern', 'browser-suite-*', '--name', 'browser-results'], check=True)
        evidence = source_runs(directory, sorted(args.runs), manifest)
    commit = subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()
    timings, plan = refresh(load(plan_path), manifest, evidence, commit, args.max_shards,
                            load(args.profile) if args.profile else None)
    write(BASELINES / 'browser-suite-timings.json', timings)
    write(plan_path, plan)


if __name__ == '__main__':
    main()
