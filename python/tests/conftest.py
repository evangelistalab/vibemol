import json
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests" / "e2e"))

from helpers import run_http_server


@pytest.fixture(scope="session")
def app_url():
    with run_http_server(ROOT) as url:
        yield url


@pytest.fixture(scope="session")
def browser():
    from playwright.sync_api import sync_playwright

    with sync_playwright() as playwright:
        instance = playwright.chromium.launch(headless=True, args=["--use-angle=swiftshader"])
        try:
            yield instance
        finally:
            instance.close()


@pytest.fixture
def page(browser):
    context = browser.new_context(viewport={"width": 1440, "height": 1080})
    try:
        yield context.new_page()
    finally:
        context.close()


@pytest.fixture(scope="module")
def reference():
    path = pathlib.Path(__file__).parent / "data" / "cyclopropene_sa2cas43_properties.json"
    return json.loads(path.read_text())


class RecordingViewer:
    def __init__(self):
        self.calls = []
        self.futures = []

    def _record(self, method, *args, **kwargs):
        future = object()
        self.calls.append((method, args, kwargs))
        self.futures.append(future)
        return future

    def load(self, *args, **kwargs):
        return self._record("load", *args, **kwargs)

    def show_orbitals(self, *args, **kwargs):
        return self._record("show_orbitals", *args, **kwargs)

    def set_atom_vectors(self, *args, **kwargs):
        return self._record("set_atom_vectors", *args, **kwargs)

    def set_arrow(self, *args, **kwargs):
        return self._record("set_arrow", *args, **kwargs)



@pytest.fixture
def recording_viewer():
    return RecordingViewer()
