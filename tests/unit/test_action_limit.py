import pathlib
import sys
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'tests/e2e'))

try:
    from playwright.sync_api import Locator, Page
except ImportError:
    Locator = None

import helpers


@unittest.skipIf(Locator is None, 'Playwright is not installed')
class ActionLimit(unittest.TestCase):
    def test_actions_get_the_limit_and_waits_do_not(self):
        for owner, name in [(Locator, 'click'), (Locator, 'inner_text'), (Page, 'click'), (Page, 'screenshot')]:
            self.assertTrue(hasattr(getattr(owner, name), '__wrapped__'), name)
        for owner, name in [(Locator, 'wait_for'), (Page, 'wait_for_function'), (Page, 'wait_for_selector'),
                            (Page, 'goto'), (Page, 'reload'), (Page, 'set_content')]:
            self.assertFalse(hasattr(getattr(owner, name), '__wrapped__'), name)

    def test_an_explicit_limit_wins(self):
        seen = []

        class Fake:
            def click(self, *, timeout=None):
                seen.append(timeout)

        # The wrapper only fills in a missing limit.
        wrapped = helpers.with_action_limit(Fake.click)
        wrapped(Fake())
        wrapped(Fake(), timeout=5)
        self.assertEqual(seen, [helpers.ACTION_TIMEOUT_MS, 5])


if __name__ == '__main__':
    unittest.main()
