"""Browser-independent contracts for the MCP server."""

import asyncio
import json
from pathlib import Path
import re
import subprocess
import sys
from unittest.mock import AsyncMock, Mock

import pytest

pytest.importorskip("mcp")
pytest.importorskip("playwright")

from vibemol.mcp.browser import Browser, filter_requests
from vibemol.mcp.notes import INSTRUCTIONS, NOTES
from vibemol.mcp.tools import LOCAL_NAMES, registry_tools, result

ROOT = Path(__file__).resolve().parents[2]
DESCRIPTORS = json.loads((ROOT / "tests/unit/fixtures/command-inventory.json").read_text())


def test_descriptors_and_notes():
    commands, tools = registry_tools(DESCRIPTORS)
    assert len(tools) == len(commands) == 60
    for descriptor, tool in zip(DESCRIPTORS, tools, strict=True):
        assert commands[tool.name] == descriptor
        assert tool.name == descriptor["id"].replace(".", "_")
        assert tool.title == descriptor["title"] == tool.annotations.title
        assert tool.description.startswith(tool.title)
        assert tool.input_schema == descriptor["params"]
        assert tool.annotations.read_only_hint == (not descriptor["mutates"])
        assert tool.annotations.destructive_hint == (descriptor["undo"] == "reset")
        assert tool.annotations.open_world_hint == (descriptor["id"] == "files.importPubChem")
        assert tool.annotations.idempotent_hint is None
    assert NOTES.keys() <= commands.keys()
    for name in ("build_validate", "build_apply"):
        assert "summary.formula" in NOTES[name]
        assert "growAtom element,anchor,direction/position,bondOrder,attachPolicy" in NOTES[name]
    assert len(INSTRUCTIONS.splitlines()) == 5
    for note in [*NOTES.values(), INSTRUCTIONS]:
        assert len(note.split()) <= 120
        for name in re.findall(r"\b[a-z][A-Za-z0-9]*(?:[_.][A-Za-z0-9]+)+\b", note):
            if name not in {"value.predicted", "options.units", "summary.formula"}:
                assert name.replace(".", "_") in commands.keys() | LOCAL_NAMES, name


@pytest.mark.parametrize("ids", [["one.two", "one_two"], ["local.save_export"], ["results.check"]])
def test_collision(ids):
    with pytest.raises(ValueError, match="Duplicate"):
        registry_tools([dict(DESCRIPTORS[0], id=name) for name in ids])


@pytest.mark.parametrize("value", [{"hello": 1}, "hello", [1, 2], None])
def test_value(value):
    reply = result({"ok": True, "value": value})
    expected = value if isinstance(value, dict) else {"value": value}
    assert not reply.is_error
    assert json.loads(reply.content[0].text) == reply.structured_content == expected


def test_images_and_large_text():
    raw = dict(mime="image/png", width=2, height=3, dataBase64="YWJj")
    reply = result({"ok": True, "value": raw})
    image, text = reply.content
    assert (image.type, image.mime_type, image.data) == ("image", "image/png", raw["dataBase64"])
    assert json.loads(text.text) == reply.structured_content == dict(width=2, height=3, mime="image/png")
    raw["mime"] = "image/svg+xml"
    svg = result({"ok": True, "value": raw})
    assert len(svg.content) == 1 and "local_save_export" in svg.content[0].text
    assert json.loads(svg.content[0].text) == svg.structured_content
    assert "dataBase64" not in svg.structured_content
    size = 100_000 - len(json.dumps({"value": ""}))
    assert len(result({"ok": True, "value": "a"*size}).content[0].text) == 100_000
    long = result({"ok": True, "value": "a"*(size+1)})
    assert long.structured_content == {"truncated": True, "length": 100_001}
    assert long.content[0].text.splitlines()[0] == json.dumps({"value": "a"*(size+1)})[:2000]
    assert "100001" in long.content[0].text and "local_save_export" in long.content[0].text


def test_error_dialog_and_workspace_reset():
    error = {"code": "rejected", "message": "Invalid atom", "details": {"index": 1}}
    dialog = {"type": "confirm", "message": "Convert?"}
    reply = result({"ok": False, "error": error}, dialog=dialog, reset=True)
    assert reply.is_error
    assert json.loads(reply.content[0].text) == reply.structured_content == {
        **error, "dialog": dialog, "workspaceReset": True,
    }


def test_import_without_extra():
    code = """
import sys
from importlib.abc import MetaPathFinder
class Block(MetaPathFinder):
    def find_spec(self, fullname, *args):
        if fullname.split('.')[0] in ('playwright', 'mcp'):
            raise AssertionError(fullname)
sys.meta_path.insert(0, Block())
import vibemol
assert not {'playwright', 'mcp'}.intersection(sys.modules)
"""
    subprocess.run([sys.executable, "-c", code], check=True)
    code = """
import sys
sys.modules['mcp'] = None
try:
    import vibemol.mcp
except ImportError as exc:
    assert '3.11' in str(exc) and 'vibemol-widget[mcp]' in str(exc)
else:
    raise AssertionError('missing dependency did not stop import')
"""
    subprocess.run([sys.executable, "-c", code], check=True)


@pytest.mark.parametrize("host,blocked", [
    ("www.googletagmanager.com", True), ("google-analytics.com", True),
    ("region1.google-analytics.com", True), ("pubchem.ncbi.nlm.nih.gov", False),
    ("notgoogle-analytics.com", False), ("google-analytics.com.example", False),
])
def test_analytics(host, blocked):
    route = Mock(abort=AsyncMock(), continue_=AsyncMock())
    route.request.url = "https://" + host + "/script"
    asyncio.run(filter_requests(route))
    assert route.abort.await_count == int(blocked)
    assert route.continue_.await_count == int(not blocked)


def test_closed_page_reopens_once_without_replaying_command():
    async def exercise():
        browser = Browser("http://localhost", (800, 600))
        browser.page = Mock()
        browser.page.is_closed.return_value = True
        browser._open = AsyncMock()
        browser._run = AsyncMock(side_effect=RuntimeError("second failure"))
        with pytest.raises(RuntimeError, match="second failure"):
            await browser.run("build.apply", {})
        assert browser.reset
        browser._open.assert_awaited_once()
        browser._run.assert_awaited_once()
    asyncio.run(exercise())


def test_shutdown_runs_once(monkeypatch):
    from vibemol.mcp.__main__ import Shutdown

    async def exercise():
        browser = AsyncMock()
        exit_process = Mock()
        monkeypatch.setattr("vibemol.mcp.__main__.os._exit", exit_process)
        shutdown = Shutdown(browser)
        task = shutdown.schedule(130)
        assert shutdown.schedule(143) is task
        assert shutdown.schedule(0) is task
        await task
        browser.close.assert_awaited_once()
        exit_process.assert_called_once_with(130)
    asyncio.run(exercise())
