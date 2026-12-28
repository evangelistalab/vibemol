import copy
import importlib.util
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('find_tested_run', ROOT / 'tools/ci/find_tested_run.py')
finder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(finder)

REPOSITORY = 'evangelistalab/vibemol'
BASE, HEAD, TREE = 'b' * 40, 'a' * 40, 'c' * 40
RUN = {'id': 7, 'event': 'pull_request', 'head_sha': HEAD, 'conclusion': 'success', 'run_attempt': 1,
       'head_repository': {'full_name': REPOSITORY}}
RESULT = {'matchesAcceptedBaseline': True, 'artifactIdentity': {
    'tree': TREE, 'ciRunAttempt': '1', 'ciRunUrl': f'https://github.com/{REPOSITORY}/actions/runs/7'}}


class FindTestedRunTests(unittest.TestCase):
    def search(self, parents=(BASE, HEAD), runs=(RUN,), result=RESULT):
        """Run the whole command with fixed answers; return its output value and summary."""
        def output(*command):
            if command[:2] == ('git', 'rev-list'):
                return ' '.join(['d' * 40, *parents])
            if command[:2] == ('git', 'rev-parse'):
                return TREE
            if command[:2] == ('gh', 'api'):
                return json.dumps({'workflow_runs': list(runs)})
            if isinstance(result, Exception):
                raise result
            Path(command[command.index('--dir') + 1], 'browser-results.json').write_text(json.dumps(result))
            return ''

        with tempfile.TemporaryDirectory() as folder:
            paths = {name: str(Path(folder) / name) for name in ('GITHUB_OUTPUT', 'GITHUB_STEP_SUMMARY')}
            with patch.dict(os.environ, {'GITHUB_REPOSITORY': REPOSITORY, **paths}), \
                    patch.object(finder, 'output', output), patch('builtins.print'):
                self.assertEqual(finder.main(), 0)
            return tuple(Path(paths[name]).read_text() for name in ('GITHUB_OUTPUT', 'GITHUB_STEP_SUMMARY'))

    def test_a_merge_with_the_tested_tree_is_not_tested_again(self):
        value, summary = self.search()
        self.assertEqual(value, 'tested=true\n')
        self.assertIn(f'https://github.com/{REPOSITORY}/actions/runs/7', summary)

    def test_only_a_two_parent_merge_can_skip(self):
        for parents in ((), (BASE,), (BASE, HEAD, HEAD)):
            with self.subTest(parents=len(parents)):
                self.assertEqual(self.search(parents=parents)[0], 'tested=false\n')

    def test_other_runs_do_not_count(self):
        for change in ({'event': 'workflow_dispatch'}, {'event': 'push'}, {'head_sha': BASE}, {'run_attempt': 2},
                       {'conclusion': 'failure'}, {'conclusion': 'cancelled'}, {'conclusion': None},
                       {'head_repository': {'full_name': 'someone/vibemol'}}):
            with self.subTest(change=change):
                self.assertEqual(self.search(runs=[{**RUN, **change}])[0], 'tested=false\n')
        self.assertEqual(self.search(runs=[])[0], 'tested=false\n')

    def test_the_recorded_tree_and_identity_must_match(self):
        for key, value in (('tree', BASE), ('ciRunAttempt', '2'), ('ciRunUrl', None)):
            result = copy.deepcopy(RESULT)
            result['artifactIdentity'][key] = value
            with self.subTest(key=key):
                self.assertEqual(self.search(result=result)[0], 'tested=false\n')
        self.assertEqual(self.search(result={**RESULT, 'matchesAcceptedBaseline': False})[0], 'tested=false\n')

    def test_an_error_means_that_the_full_tests_run(self):
        for result in (subprocess.CalledProcessError(1, 'gh'), subprocess.TimeoutExpired('gh', 120),
                       FileNotFoundError('gh'), {}, [], None):
            with self.subTest(result=repr(result)):
                value, summary = self.search(result=result)
                self.assertEqual(value, 'tested=false\n')
                self.assertIn('The full tests run.', summary)
        self.assertEqual(self.search(runs=[{}])[0], 'tested=false\n')


class WorkflowConditionTests(unittest.TestCase):
    CONDITION = "    if: ${{ !cancelled() && needs.tested-tree.outputs.tested != 'true' }}\n"

    def jobs(self):
        text = (ROOT / '.github/workflows/ci.yml').read_text().split('\njobs:\n', 1)[1]
        parts = re.split(r'(?m)^  ([\w-]+):\n', text)
        return dict(zip(parts[1::2], parts[2::2]))

    def test_every_job_is_skipped_only_for_a_tested_tree(self):
        jobs = self.jobs()
        search = jobs.pop('tested-tree')
        self.assertIn("    if: github.event_name == 'push'\n", search)
        self.assertIn('run: python3 tools/ci/find_tested_run.py', search)
        for name in ('forte2-compat', 'psi4-compat'):
            self.assertIn("    if: github.event_name != 'push'\n", jobs.pop(name))
        browsers = jobs.pop('e2e')
        self.assertIn('    needs: browser-plan\n', browsers)
        self.assertIn("    if: ${{ !cancelled() && needs.browser-plan.result == 'success' }}\n", browsers)
        self.assertEqual(set(jobs), {'checks-and-unit', 'browser-plan', 'shared-assertion-probe', 'browser-gate',
                                     'characterization', 'characterization-gate', 'webkit-properties', 'python-widget'})
        for name, text in jobs.items():
            with self.subTest(job=name):
                self.assertEqual(text.count(self.CONDITION), 1)
                self.assertRegex(text, r'(?m)^    needs: (tested-tree|\[tested-tree, .+\])$')


if __name__ == '__main__':
    unittest.main()
