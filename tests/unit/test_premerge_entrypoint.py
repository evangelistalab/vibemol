"""The additive API matrix must execute after the original browser retires."""
import contextlib
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tests/e2e'))
import premerge
import atomic_identity
import edit_api
import edit_testing_adapters
from checkpoint_contract import require_checkpoint_counts


class PremergeEntrypointTests(unittest.TestCase):
    def test_matrix_is_reached_once_after_original_browser_retirement(self):
        browser = MagicMock()
        playwright = MagicMock()
        playwright.chromium.launch.return_value = browser
        original_names = ('scene_creation', 'molecule_styles', 'orbital_reference_presets', 'imports',
                          'psi4_frequencies', 'cfour_frequencies', 'xyz_units', 'clipboard_roundtrip',
                          'clipboard_edit_selection',
                          'persistence', 'batch_export', 'orbital_group_appearance', 'molden_group_appearance',
                          'molden_browsing', 'molden_fractional_occupations', 'arithmetic', 'synchronized_trajectories')
        calls = []
        def commands(original_browser, url):
            self.assertIs(original_browser, browser)
            self.assertEqual(url, 'http://fixture')
            self.assertEqual(browser.new_context.call_count, 18)
            calls.append('commands')
        def embed_bridge(original_browser, url):
            self.assertIs(original_browser, browser)
            self.assertEqual(url, 'http://fixture')
            calls.append('embed bridge')
        def matrix(output):
            browser.close.assert_called_once_with()
            self.assertEqual(output, premerge.ARTIFACTS/'validated-edit-api')
            calls.append('matrix')
        def bridges(output):
            browser.close.assert_called_once_with()
            self.assertEqual(calls, ['commands', 'embed bridge', 'matrix'])
            self.assertEqual(output, premerge.ARTIFACTS/'edit-testing-adapters')
            calls.append('bridges')
        with contextlib.ExitStack() as stack:
            stack.enter_context(patch.object(premerge, 'run_http_server', return_value=contextlib.nullcontext('http://fixture')))
            stack.enter_context(patch.object(premerge, 'sync_playwright', return_value=contextlib.nullcontext(playwright)))
            for name in original_names:
                stub = lambda page, dialogs: None
                stub.__name__ = name
                stack.enter_context(patch.object(premerge, name, stub))
            stack.enter_context(patch.object(atomic_identity, 'run', lambda page, dialogs: None))
            stack.enter_context(patch.object(premerge, 'run_commands', commands))
            history = stack.enter_context(patch.object(premerge, 'run_history_cases'))
            grids = stack.enter_context(patch.object(premerge, 'run_molden_grid_cases'))
            gaps = stack.enter_context(patch.object(premerge, 'run_registry_gap_cases'))
            colours = stack.enter_context(patch.object(premerge, 'run_scene_element_color_cases'))
            styles = stack.enter_context(patch.object(premerge, 'run_scene_style_cases'))
            measure_surface = stack.enter_context(patch.object(premerge, 'run_measure_surface_cases'))
            surface_mesh = stack.enter_context(patch.object(premerge, 'run_surface_mesh_cases'))
            enclosed_percent = stack.enter_context(patch.object(premerge, 'run_enclosed_percent_cases'))
            ordered_surfaces = stack.enter_context(patch.object(premerge, 'run_ordered_surface_cases'))
            glass = stack.enter_context(patch.object(premerge, 'run_glass_cases'))
            builds = stack.enter_context(patch.object(premerge, 'run_build_command_cases'))
            stack.enter_context(patch.object(premerge, 'run_embed_bridge', embed_bridge))
            stack.enter_context(patch.object(edit_api, 'run_matrix', matrix))
            stack.enter_context(patch.object(edit_testing_adapters, 'run_matrix', bridges))
            self.assertEqual(premerge.main(), 0)
        history.assert_called_once_with(browser, 'http://fixture')
        grids.assert_called_once_with(browser, 'http://fixture', premerge.MOLDEN_GRID_OBSERVER)
        gaps.assert_called_once_with(browser, 'http://fixture')
        builds.assert_called_once_with(browser, 'http://fixture')
        colours.assert_called_once_with(browser, 'http://fixture')
        styles.assert_called_once_with(browser, 'http://fixture')
        measure_surface.assert_called_once_with(browser, 'http://fixture')
        surface_mesh.assert_called_once_with(browser, 'http://fixture')
        enclosed_percent.assert_called_once_with(browser, 'http://fixture')
        ordered_surfaces.assert_called_once_with(browser, 'http://fixture')
        glass.assert_called_once_with(browser, 'http://fixture')
        self.assertEqual(calls, ['commands', 'embed bridge', 'matrix', 'bridges'])
        self.assertEqual(browser.new_context.call_count, 18)

    def test_step3b_completion_requires_the_full_receipt(self):
        manifest = json.loads((ROOT/'tests/baselines/browser-suite.json').read_text())
        expected_count = manifest['checkpointCounts']['tests/e2e/premerge.py']['step3b-command-completion']
        regular = dict(restoredSceneCount=1, restoredSourceCount=1, dialogCount=1)
        step3b = premerge.STEP3B_COMMAND_COMPLETION
        for receipt in (step3b, {**step3b, 'successes': 0}, {**step3b, 'rejections': 30}):
            output = io.StringIO()
            with self.subTest(receipt=receipt), patch.object(premerge, 'commands', return_value=regular), \
                 patch.object(premerge, 'step3b_command_cases', return_value=receipt), \
                 patch.object(premerge, 'write_failure_artifacts'), contextlib.redirect_stdout(output):
                if receipt == step3b:
                    premerge.run_commands(MagicMock(), 'http://fixture')
                    records = [line for line in output.getvalue().splitlines()
                               if line.startswith('[step3b-command-completion] ')]
                    self.assertEqual(len(records), expected_count)
                    self.assertEqual(json.loads(records[0].split(' ', 1)[1]), step3b)
                else:
                    with self.assertRaises(AssertionError):
                        premerge.run_commands(MagicMock(), 'http://fixture')
                    self.assertNotIn('[step3b-command-completion]', output.getvalue())

    def test_commands_completion_is_required_exactly_once(self):
        manifest = json.loads((ROOT/'tests/baselines/browser-suite.json').read_text())
        suite = 'tests/e2e/premerge.py'
        expected = manifest['checkpointCounts']
        marker = 'commands-completion'
        expected_count = expected[suite][marker]
        other_records = [f'[{name}] {{}}' for name, count in expected[suite].items()
                         if name != marker for _ in range(count)]
        receipt = dict(restoredSceneCount=1, restoredSourceCount=1, dialogCount=1)
        output = io.StringIO()
        with patch.object(premerge, 'commands', return_value=receipt), \
             patch.object(premerge, 'step3b_command_cases', return_value=premerge.STEP3B_COMMAND_COMPLETION), \
             contextlib.redirect_stdout(output):
            premerge.run_commands(MagicMock(), 'http://fixture')
        records = [line for line in output.getvalue().splitlines() if line.startswith(f'[{marker}] ')]
        self.assertEqual(len(records), expected_count)
        self.assertEqual(json.loads(records[0].split(' ', 1)[1]), receipt)
        for count in (0, expected_count, expected_count + 1):
            log = '\n'.join(other_records + records[:1] * count)
            with self.subTest(count=count), contextlib.redirect_stdout(io.StringIO()):
                if count == expected_count:
                    self.assertTrue(require_checkpoint_counts(log, suite, expected)['passed'])
                else:
                    with self.assertRaises(AssertionError):
                        require_checkpoint_counts(log, suite, expected)

        output = io.StringIO()
        with patch.object(premerge, 'commands', return_value=None), patch.object(premerge, 'write_failure_artifacts'):
            with contextlib.redirect_stdout(output), self.assertRaises(AssertionError):
                premerge.run_commands(MagicMock(), 'http://fixture')
        self.assertNotIn(f'[{marker}]', output.getvalue())


if __name__ == '__main__':
    unittest.main()
