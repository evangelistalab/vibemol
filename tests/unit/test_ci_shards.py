"""Exercise the artifact boundary: no missing suites, accepted failures, or repeats can be hidden."""
import copy
import hashlib
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/e2e'))
sys.path.insert(0, str(ROOT / 'tools/ci'))
import browser_parts
import browser_suite
from workflow_fixtures import marked_log
import join_browser_shards
import join_characterize
from ci_evidence import artifact_identity, digest
import refresh_shard_plan


class BrowserJoinTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.inputs = pathlib.Path(self.temp.name) / 'inputs'
        self.output = pathlib.Path(self.temp.name) / 'joined'
        self.identity = artifact_identity()
        self.manifest = json.loads(browser_suite.MANIFEST.read_text())
        self.plan = json.loads(browser_suite.SHARDS.read_text())
        self.plan.pop('parts', None)
        seen = set()
        for shard in self.plan['shards']:
            whole = []
            for entry in shard['suites']:
                suite = browser_parts.suite_path(entry)
                if suite not in seen:
                    whole.append(suite)
                    seen.add(suite)
            shard['suites'] = whole
        self.plan['shards'] = [shard for shard in self.plan['shards'] if shard['suites']]
        self.paths = {}
        for shard in self.plan['shards']:
            folder = self.inputs / ('browser-suite-' + shard['name']) / 'browser-suite'
            folder.mkdir(parents=True)
            report = {'artifactIdentity': self.identity, 'shard': shard['name'],
                      'shardPlanSha256': digest(browser_suite.SHARDS), 'executionComplete': True,
                      'wallTimeSeconds': 100.0, 'suites': []}
            for test in shard['suites']:
                failed = test in self.manifest['knownDefects']
                log = marked_log(pathlib.Path(test).name) if failed else 'Suite passed\n'
                for marker, count in self.manifest.get('checkpointCounts', {}).get(test, {}).items():
                    log += ''.join('['+marker+'] '+json.dumps(dict(actual=i, expected=i))+'\n' for i in range(count))
                raw = folder / pathlib.Path(test).stem / 'run.log'
                raw.parent.mkdir()
                raw.write_text(log)
                counts = browser_suite.require_checkpoint_counts(log, test, self.manifest.get('checkpointCounts', {}))
                report['suites'].append({'test': test, 'exitCode': 1 if failed else 0,
                    'processExitCode': 1 if failed else 0, 'checkpointCounts': counts['actual'], 'checkpointEvidence': counts,
                    'testSha256': digest(ROOT / test), 'wallTimeSeconds': 1.0, 'knownDefect': failed,
                    **browser_suite.failure_details(log, test, (ROOT / test).read_text())})
            browser_suite.finish_report(report, self.manifest, aggregate=False)
            path = folder / 'browser-results.json'
            path.write_text(json.dumps(report))
            self.paths[shard['name']] = path

    def shard_for(self, suite):
        test = f'tests/e2e/{suite}.py'
        return next(shard['name'] for shard in self.plan['shards'] if test in shard['suites'])

    def join(self):
        read_text = pathlib.Path.read_text
        def read(path, *args, **kwargs):
            if path == browser_suite.SHARDS:
                return json.dumps(self.plan)
            return read_text(path, *args, **kwargs)
        with patch.object(pathlib.Path, 'read_text', read):
            return join_browser_shards.join_reports(self.inputs, self.output, expected_identity=self.identity)

    def change_report(self, shard, mutate):
        path = self.paths[shard]
        report = json.loads(path.read_text())
        mutate(report)
        path.write_text(json.dumps(report))

    def test_full_gate_is_joined_once_and_workers_never_claim_it(self):
        for path in self.paths.values():
            self.assertIsNone(json.loads(path.read_text())['matchesAcceptedBaseline'])
        report = self.join()
        self.assertTrue(report['matchesAcceptedBaseline'])
        self.assertEqual((report['passed'], report['failed'], report['total']), (39, 0, 39))
        self.assertEqual(report['issue11Workflow'], {'status':'passed'})
        self.assertTrue(all(e['rawFailureIndependentlyVerified'] for e in report['suites']))

    def test_additional_failure_is_reported_and_rejects_gate(self):
        def fail(report):
            entry = next(e for e in report['suites'] if e['test'].endswith('/accessibility.py'))
            entry['exitCode'] = 1
            entry['processExitCode'] = 1
        self.change_report(self.shard_for('accessibility'), fail)
        report = self.join()
        self.assertEqual((report['passed'], report['failed'], report['total']), (38, 1, 39))
        self.assertFalse(report['matchesAcceptedBaseline'])
        self.assertEqual(report['unexpectedFailures'], ['tests/e2e/accessibility.py'])

    def test_raw_log_cannot_be_overruled_by_recorded_classification(self):
        def forge(report):
            entry=next(e for e in report['suites'] if e['test']=='tests/e2e/mode_consistency.py')
            entry['failureWorkflow']={'id':'coordinates-delete-selection-card'}
        self.change_report(self.shard_for('mode_consistency'),forge)
        with self.assertRaisesRegex(AssertionError,'Raw failure details differ'):
            self.join()

    def test_other_smoke_workflow_rejects_additional_failing_suite(self):
        raw = self.paths['smoke'].parent / 'smoke/run.log'
        raw.write_text(raw.read_text()+'Traceback (most recent call last):\n  File "/repo/tests/e2e/smoke.py", line 123, in main\n    assert False\nAssertionError\n')
        def update(report):
            entry = report['suites'][0]
            entry.update(browser_suite.failure_details(raw.read_text(), entry['test'], (ROOT / entry['test']).read_text()))
            entry['knownDefect'] = False
            entry['exitCode'] = 1
            entry['processExitCode'] = 1
        self.change_report('smoke', update)
        report = self.join()
        self.assertEqual(report['failed'], 1)
        self.assertFalse(report['matchesAcceptedBaseline'])
        self.assertEqual(report['issue11Workflow']['status'], 'unexpected smoke failure')

    def test_formerly_accepted_coordinates_workflow_is_now_rejected(self):
        raw=self.paths[self.shard_for('mode_consistency')].parent/'mode_consistency/run.log'
        raw.write_text(marked_log('mode_consistency.py'))
        def fail(report):
            entry=next(e for e in report['suites'] if e['test']=='tests/e2e/mode_consistency.py')
            entry.update(exitCode=1,processExitCode=1,knownDefect=False,
                **browser_suite.failure_details(raw.read_text(),entry['test'],(ROOT/entry['test']).read_text()))
        self.change_report(self.shard_for('mode_consistency'),fail)
        report=self.join()
        self.assertEqual((report['passed'],report['failed'],report['total']),(38,1,39))
        self.assertFalse(report['matchesAcceptedBaseline'])
        self.assertEqual(report['unexpectedFailures'],['tests/e2e/mode_consistency.py'])

    def test_missing_duplicate_unfinished_or_changed_source_shard_rejects(self):
        original = self.paths['smoke'].read_text()
        self.paths['smoke'].unlink()
        with self.assertRaisesRegex(AssertionError, 'Missing or duplicate'):
            self.join()
        self.paths['smoke'].write_text(original)
        for mutation, message in (
            (lambda r: r.update(shard='looks'), 'Wrong shard identities'),
            (lambda r: r.update(executionComplete=False), 'Shard did not finish'),
            (lambda r: r['artifactIdentity'].update(ciRunAttempt='different'), 'source/run identity'),
            (lambda r: r['suites'][0].update(testSha256='different'), 'Different test source'),
            (lambda r: r.update(suites=r['suites'] * 2), 'coverage/order'),
        ):
            with self.subTest(message=message):
                self.change_report('smoke', mutation)
                with self.assertRaisesRegex(AssertionError, message):
                    self.join()
                self.paths['smoke'].write_text(original)

    def test_plan_requires_all_39_once_and_dedicated_smoke(self):
        for mutation in (
            lambda p: p['shards'][0]['suites'].clear(),
            lambda p: p['shards'][2]['suites'].append(p['shards'][0]['suites'][0]),
            lambda p: p['shards'][0]['suites'].append(p['shards'][2]['suites'].pop()),
        ):
            plan = copy.deepcopy(self.plan)
            mutation(plan)
            with self.assertRaises(AssertionError):
                browser_suite.shard_assignments(plan, self.manifest)

    def test_worker_retains_unexpected_exit_and_defers_acceptance_to_join(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'out/test-artifacts') as folder:
            def execute(command, **kwargs):
                kwargs['stdout'].write('AssertionError: a new failure\n')
                return Mock(returncode=1)
            with patch.object(sys, 'argv', ['browser_suite.py', '--shard', 'smoke']), \
                    patch.dict(os.environ, {'VIBEMOL_TEST_ARTIFACT_DIR': folder}), \
                    patch.object(browser_suite, 'artifact_identity', return_value=self.identity), \
                    patch.object(browser_suite.subprocess, 'run', side_effect=execute) as run:
                self.assertEqual(browser_suite.main(), 0)
            run.assert_called_once()
            report = json.loads((pathlib.Path(folder) / 'browser-results.json').read_text())
            self.assertEqual(report['suites'][0]['exitCode'], 1)
            self.assertFalse(report['suites'][0]['knownDefect'])
            self.assertIsNone(report['matchesAcceptedBaseline'])
            self.assertTrue(report['executionComplete'])
            self.assertGreaterEqual(report['suites'][0]['wallTimeSeconds'], 0)

    def test_green_process_without_declared_api_checkpoints_cannot_pass_join(self):
        raw = self.paths[self.shard_for('premerge')].parent/'premerge/run.log'
        raw.write_text('Suite passed\n')
        with self.assertRaisesRegex(AssertionError, "'edit-api': 0"):
            self.join()

    def test_count_in_report_cannot_replace_missing_raw_evidence(self):
        def forge(report):
            entry = next(e for e in report['suites'] if e['test']=='tests/e2e/premerge.py')
            entry['checkpointCounts']['edit-api'] = 116
        self.change_report(self.shard_for('premerge'), forge)
        with self.assertRaisesRegex(AssertionError, 'Recorded checkpoint counts differ'):
            self.join()

    def test_join_rejects_missing_or_duplicate_step3b_expectations_in_manifest(self):
        original_read = pathlib.Path.read_text
        for checkpoints in ({}, {'step3b-command-completion': 2}):
            manifest = copy.deepcopy(self.manifest)
            premerge = manifest['checkpointCounts']['tests/e2e/premerge.py']
            del premerge['step3b-command-completion']
            premerge.update(checkpoints)

            def read_text(file, *args, **kwargs):
                if file == browser_suite.MANIFEST:
                    return json.dumps(manifest)
                return original_read(file, *args, **kwargs)

            with self.subTest(checkpoints=checkpoints), patch.object(pathlib.Path, 'read_text', read_text):
                with self.assertRaisesRegex(AssertionError, 'step3b-command-completion|Recorded checkpoint'):
                    self.join()

    def test_each_new_cardinality_is_recomputed_by_join(self):
        for suite,marker in [('look_references','registry-readback'),
                                   ('axis_gizmo','escape-native-case'),
                                   ('edit_tool','metal-native-case'),
                                   ('premerge','atomic-identity-rejection'),
                                   ('premerge','edit-testing-case'),
                                   ('premerge','step3b-command-completion'),
                                   ('premerge','history-command-completion'),
                                   ('premerge','registry-gaps-completion'),
                                   ('premerge','scene-element-colors-completion'),
                                   ('premerge','scene-styles-completion'),
                                   ('premerge','measure-surface-completion'),
                                   ('premerge','surface-mesh-completion'),
                                   ('premerge','enclosed-percent-completion'),
                                   ('premerge','ordered-surfaces-completion'),
                                   ('premerge','glass-completion'),
                                   ('premerge','build-commands-completion'),
                                   ('premerge','molden-grid-completion'),
                                   ('build_panel','retired-cache-case')]:
            raw=self.paths[self.shard_for(suite)].parent/suite/'run.log'
            original=raw.read_text()
            raw.write_text('\n'.join(line for line in original.splitlines()if not line.startswith('['+marker+'] '))+'\n')
            try:
                with self.subTest(suite=suite), self.assertRaisesRegex(AssertionError,marker):self.join()
            finally:raw.write_text(original)


class BrowserPartTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads(browser_suite.SHARDS.read_text())
        self.manifest = json.loads(browser_suite.MANIFEST.read_text())
        self.suite = browser_parts.PREMERGE

    def test_plan_and_independent_section_sources(self):
        plan = browser_suite.shard_assignments(self.plan, self.manifest)
        specs = self.plan['parts'][self.suite]
        sections = [name for spec in specs.values() for name in spec['sections']]
        self.assertCountEqual(sections, browser_parts.PREMERGE_SECTIONS)
        self.assertCountEqual([entry for shard in plan.values() for entry in shard],
                              browser_parts.expected_entry_points(self.plan, self.manifest))
        before = browser_parts.section_hashes(self.suite, sections, lambda path:
            subprocess.check_output(['git', 'show', '48b7bef6ac22aee74ba1dfb46a323872686cf0ce:'+path],
                                    cwd=ROOT, text=True))
        after = browser_parts.section_hashes(self.suite, sections, lambda path: (ROOT/path).read_text())
        # 0.10.31 adds the native regressions for #122 and #116; 0.15.0 lists the two Glass looks.
        closeout_hashes = {
            'molecule_styles': 'a2168ef2e1450c3ad60c64e8e0e36110d370af1b6f927aa6c71fafffc13a38ec',
            'molden_browsing': 'becca07000b871ca7760bf751236ca5fe60894d25df18ba6d329c3293a304ae7',
            'molden_fractional_occupations': '3d575095dfa587c9c5265acc1edbd656eee93e19f55b8d9eeb64e34d6236e1bb',
        }
        for section in closeout_hashes:
            self.assertNotEqual(before[section], after[section], section)
        self.assertEqual(before | closeout_hashes, after)

    def test_missing_duplicate_and_false_checkpoint_plan_entries_fail(self):
        for mutation in ('missing', 'duplicate', 'checkpoint'):
            with self.subTest(mutation=mutation):
                plan = copy.deepcopy(self.plan)
                groups = plan['parts'][self.suite]
                first = next(iter(groups.values()))
                if mutation == 'missing':
                    first['sections'].pop()
                elif mutation == 'duplicate':
                    first['sections'].append(first['sections'][0])
                else:
                    first['checkpointCounts']['commands-completion'] = 2
                with self.assertRaises(AssertionError):
                    browser_suite.shard_assignments(plan, self.manifest)

    def test_join_recomputes_part_sections_and_checkpoint_receipts(self):
        expected = self.manifest['checkpointCounts'][self.suite]
        plan = browser_suite.shard_assignments(self.plan, self.manifest)
        selected = browser_parts.select(plan, {self.suite})
        identity = artifact_identity()
        with tempfile.TemporaryDirectory() as folder:
            inputs, joined = pathlib.Path(folder)/'inputs', pathlib.Path(folder)/'joined'
            first_section_log = None
            for shard, names in selected.items():
                d = inputs / f'browser-suite-{shard}' / 'browser-suite'
                d.mkdir(parents=True)
                records = []
                for entry in names:
                    spec = browser_parts.spec(self.plan, entry)
                    start = ''.join(
                        f'[premerge-section-start] {json.dumps(dict(section=section))}\n'
                        f'[premerge-section-completion] {json.dumps(dict(section=section, wallTimeSeconds=2))}\n'
                        for section in spec['sections'])
                    log = start + ''.join(f'[{marker}] {{}}\n' * count
                                          for marker, count in spec['checkpointCounts'].items())
                    raw = d / browser_parts.artifact_folder(entry) / 'run.log'
                    raw.parent.mkdir()
                    raw.write_text(log)
                    if first_section_log is None:
                        first_section_log = raw, log
                    evidence = browser_suite.checkpoint_evidence(log, self.suite, {self.suite: expected}, spec)
                    records.append({'test': self.suite, 'entryPoint': entry, 'processExitCode': 0, 'exitCode': 0,
                                    'checkpointCounts': evidence['actual'], 'checkpointEvidence': evidence,
                                    'sections': browser_parts.completed_sections(log, spec['sections'], successful=True),
                                    'wallTimeSeconds': 2.0, 'testSha256': digest(ROOT/self.suite), 'knownDefect': False,
                                    **browser_suite.failure_details(log, self.suite)})
                (d/'browser-results.json').write_text(json.dumps({
                    'artifactIdentity': identity, 'shard': shard, 'shardPlanSha256': digest(browser_suite.SHARDS),
                    'executionComplete': True, 'wallTimeSeconds': 5.0, 'suites': records,
                }))
            def join():
                return join_browser_shards.join_reports(inputs, joined, expected_identity=identity, selected={self.suite})

            with patch.dict(os.environ, {'CI': 'true'}):
                with self.assertRaisesRegex(AssertionError, 'Subset joins are local diagnostics only'):
                    join()

            # The synthetic artifacts exercise the local subset join.
            with patch.dict(os.environ):
                os.environ.pop('CI', None)
                receipt = join()
                self.assertEqual(receipt['total'], 1)
                self.assertEqual(receipt['suites'][0]['checkpointCounts'], expected)
                self.assertTrue(receipt['matchesAcceptedBaseline'])
                raw, log = first_section_log
                raw.write_text(log.replace('[premerge-section-completion] ', '[unused-section] ', 1))
                with self.assertRaisesRegex(AssertionError, 'section completion|Incomplete successful part'):
                    join()

    def test_refresh_writes_identical_outputs_with_the_same_inputs(self):
        entries = browser_parts.expected_entry_points(self.plan, self.manifest)
        evidence = [({'runId': run}, {entry: 100 + run for entry in entries}) for run in range(1, 4)]
        with tempfile.TemporaryDirectory() as folder:
            directory = pathlib.Path(folder)
            for index in (1, 2):
                values = refresh_shard_plan.refresh(self.plan, self.manifest, evidence, 'test-source', 12)
                for name, content in zip(('timings', 'plan'), values, strict=True):
                    refresh_shard_plan.write(directory/f'{name}-{index}.json', content)
            for name in ('timings', 'plan'):
                self.assertEqual((directory/f'{name}-1.json').read_bytes(), (directory/f'{name}-2.json').read_bytes())

    def test_probe_is_a_required_independent_job_with_the_existing_command(self):
        workflow = (ROOT / '.github/workflows/ci.yml').read_text()
        probe = workflow.split('\n  shared-assertion-probe:\n', 1)[1].split('\n  forte2-compat:', 1)[0]
        gate = workflow.split('\n  browser-gate:\n', 1)[1].split('\n  characterization:', 1)[0]
        self.assertIn('needs: [tested-tree, e2e, shared-assertion-probe, forte2-compat, psi4-compat]', gate)
        self.assertIn('needs.shared-assertion-probe.result', gate)
        self.assertIn('test "$PROBE_RESULT" = success', gate)
        self.assertIn('actions/checkout@v4', probe)
        self.assertIn('run: python tests/e2e/assertion_contract_probe.py', probe)
        self.assertIn('VIBEMOL_TEST_ARTIFACT_DIR: out/test-artifacts/assertion-contract-probe', probe)
        # Only a tree that a pull request run already tested may skip the probe.
        self.assertEqual(re.findall(r'(?m)^ {4}(?:needs|if):.*$', probe), [
            '    needs: tested-tree',
            "    if: ${{ !cancelled() && needs.tested-tree.outputs.tested != 'true' }}"])
        self.assertNotIn('actions/download-artifact', probe)
        self.assertEqual(workflow.count('python tests/e2e/assertion_contract_probe.py'), 1)


class CharacterizationJoinTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.inputs = pathlib.Path(self.temp.name) / 'inputs'
        self.output = pathlib.Path(self.temp.name) / 'joined'
        self.identity = artifact_identity()
        # Small transport fixtures; the production comparator and identity validator remain real.
        self.captures = {f'fixture/{i}': {'float': 1.25, 'integer': 2, 'flag': True} for i in range(102)}
        self.expected = patch.object(join_characterize.capture, 'expected_captures', return_value=self.captures)
        self.expected.start()
        self.addCleanup(self.expected.stop)
        self.paths = {}
        for index in (1, 2):
            folder = self.inputs / f'characterize-{index}/characterize'
            folder.mkdir(parents=True)
            contexts = self.contexts()
            identities = [{'run': index, 'elementCacheIdentity': contexts}]
            report = {'artifactIdentity': self.identity, 'matrixRunIndex': index, 'runs': 1,
                'requestedRuns': 2, 'repeatComparisonPending': True, 'exactlyIdentical': None, 'deterministic': None,
                'comparison': join_characterize.capture.COMPARISON_POLICY, 'capturesPerRun': 102,
                'baseline': {'appSha256': self.identity['appSha256'], 'captureProvenance': {
                    'os': 'Linux', 'architecture': 'x86_64', 'browserName': 'chromium', 'browserVersion': 'test', 'ci': {}}},
                'browserVersion': 'test', 'wallTimeSeconds': 123.0,
                'elementCacheIdentityRuns': identities, 'elementCacheIdentity': contexts,
                'sessionCameraPin': [{'resizeBeforePin': v, 'structuredIdentical': True, 'pixelsIdentical': True} for v in (True, False)],
                'console': {str(i): {'errors': [], 'console': []} for i in range(16)}}
            self.write_captures(folder, index, self.captures, report)
            (folder / f'characterize-pixels-{index}.json').write_text(json.dumps({key: 'pixel' for key in list(self.captures)[:64]}))
            (folder / 'characterize-cache-identity.json').write_text(json.dumps({
                'artifactIdentity': self.identity, 'sourceAppSha256': self.identity['appSha256'],
                'requestedRuns': 2, 'elementCacheIdentityRuns': identities}))
            path = folder / 'characterize-evidence.json'
            path.write_text(json.dumps(report))
            self.paths[index] = path

    @staticmethod
    def contexts():
        result = []
        absent = {}
        for launch in ('workbench', 'legacy'):
            modes = ['Display', 'Measure', 'Edit'] + (['Calculations'] if launch == 'workbench' else [])
            panels = [str(i) for i in range(17 if launch == 'workbench' else 14)]
            known = copy.deepcopy(absent)
            if launch == 'workbench':
                known['elementColorBtn'] = {'id': 'elementColorBtn', 'issue': 14, 'cached': 'null'}
            for theme in ('light', 'dark'):
                identity = {'supported': True, 'nodeCount': 48, 'composition': {'live': 48-len(known), 'knownAbsent': len(known)},
                    'knownAbsent': known, 'failures': [], 'checks': {'presented checkpoint': 39 if launch == 'workbench' else 32,
                    'mode switch': len(modes)+1, 'DOM replacement': 1, 'session restore': 1, 'panel transition: panel': 2}}
                result.append({'launch': launch, 'theme': theme, 'modes': modes, 'panelOpenClosePairs': panels,
                    'identity': identity, 'exercise': join_characterize.capture.assert_element_cache_exercise(identity, modes, panels)})
        return result

    @staticmethod
    def write_captures(folder, index, captures, report):
        raw = json.dumps(captures, indent=2).encode()
        (folder / f'characterize-run-{index}.json').write_bytes(raw + b'\n')
        report['captureSha256PerRun'] = [hashlib.sha256(raw).hexdigest()]

    def join(self):
        return join_characterize.join_reports(self.inputs, self.output, expected_identity=self.identity)

    def test_two_workers_prove_exact_repeat_and_all_eight_contexts(self):
        result = self.join()
        self.assertEqual(result['runs'], 2)
        self.assertIs(result['exactlyIdentical'], True)
        self.assertEqual(len(result['elementCacheIdentityRuns']), 2)
        self.assertEqual(result['sameSessionPixelChanges'], [])

    def test_matrix_worker_runs_one_capture_and_cannot_claim_a_repeat(self):
        capture = join_characterize.capture
        folder = pathlib.Path(self.temp.name) / 'worker'
        folder.mkdir()
        with patch.object(sys, 'argv', ['characterize.py', '--matrix-run-index', '2']), \
                patch.object(capture, 'ARTIFACTS', folder), \
                patch.object(capture, 'sync_playwright') as playwright, \
                patch.object(capture, 'run_http_server'), \
                patch.object(capture, 'verify_element_caches', return_value=self.contexts()) as identities, \
                patch.object(capture, 'verify_session_camera_pin', return_value=[]), \
                patch.object(capture, 'run_once', return_value=(self.captures, {}, {})) as run:
            browser = playwright.return_value.__enter__.return_value.chromium.launch.return_value
            browser.version = 'test'
            browser.browser_type.name = 'chromium'
            self.assertEqual(capture.main(), 0)
        run.assert_called_once()
        identities.assert_called_once()
        report = json.loads((folder / 'characterize-evidence.json').read_text())
        self.assertEqual(report['matrixRunIndex'], 2)
        self.assertEqual(report['runs'], 1)
        self.assertIsNone(report['exactlyIdentical'])
        self.assertIsNone(report['deterministic'])
        self.assertTrue(report['repeatComparisonPending'])
        self.assertTrue((folder / 'characterize-run-2.json').exists())
        self.assertFalse((folder / 'characterize-run-1.json').exists())
        with patch.object(sys, 'argv', ['characterize.py', '--runs', '1']):
            with self.assertRaisesRegex(AssertionError, 'at least two runs'):
                capture.main()

    def test_missing_duplicate_or_mixed_run_cannot_certify_two_runs(self):
        path = self.paths[2]
        original = path.read_text()
        path.unlink()
        with self.assertRaisesRegex(AssertionError, 'Both matrix runs required'):
            self.join()
        for mutate, message in (
            (lambda r: r.update(matrixRunIndex=1), 'Both matrix runs required'),
            (lambda r: r['artifactIdentity'].update(tree='different'), 'source/run identity'),
            (lambda r: r.update(exactlyIdentical=True), 'One worker cannot certify'),
        ):
            path.write_text(original)
            report = json.loads(original)
            mutate(report)
            path.write_text(json.dumps(report))
            with self.assertRaisesRegex(AssertionError, message):
                self.join()

    def test_repeat_difference_inside_golden_float_tolerance_still_fails(self):
        changed = copy.deepcopy(self.captures)
        changed['fixture/0']['float'] += 1e-12
        path = self.paths[2]
        report = json.loads(path.read_text())
        self.write_captures(path.parent, 2, changed, report)
        path.write_text(json.dumps(report))
        self.assertIsNone(join_characterize.capture.first_difference(self.captures, changed))
        with self.assertRaisesRegex(AssertionError, 'Matrix runs must be exactly identical'):
            self.join()

    def test_integer_type_change_cannot_use_float_tolerance(self):
        changed = copy.deepcopy(self.captures)
        changed['fixture/0']['integer'] = 2.0
        for index, path in self.paths.items():
            report = json.loads(path.read_text())
            self.write_captures(path.parent, index, changed, report)
            path.write_text(json.dumps(report))
        with self.assertRaisesRegex(AssertionError, 'int != float'):
            self.join()

    def test_missing_observer_and_unknown_absence_reject_identity_sweep(self):
        for mutate, message in (
            (lambda c: c['identity']['checks'].update({'mode switch': len(c['modes'])}), 'mode switch:'),
            (lambda c: c['identity']['knownAbsent']['elementColorBtn'].update(issue=999), 'issue/ID/disposition'),
        ):
            contexts = self.contexts()
            mutate(contexts[0])
            with self.assertRaisesRegex(AssertionError, message):
                join_characterize.validate_identity_contexts(contexts)


if __name__ == '__main__':
    unittest.main()
