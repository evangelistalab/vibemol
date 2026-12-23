"""Exercise the installed console script through the SDK's stdio transport."""

import asyncio
from base64 import b64decode
from contextlib import asynccontextmanager
import json
import math
import os
from pathlib import Path
import selectors
import signal
import shutil
import subprocess
import sys
import time

import pytest

pytest.importorskip("mcp")
pytest.importorskip("playwright")

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from playwright.sync_api import sync_playwright
import psutil

from helpers import run_http_server

ROOT = Path(__file__).resolve().parents[2]
WATER = ROOT / "tests/fixtures/results/v2/documents/forte2-water-analysis.vibemol.json"
COMMANDS = json.loads((ROOT / "tests/unit/fixtures/command-inventory.json").read_text())


@asynccontextmanager
async def client(*args):
    executable = shutil.which("vibemol-mcp")
    assert executable, "Install the mcp extra to test its entry point"
    server = StdioServerParameters(command=executable, args=list(args))
    before = set(psutil.Process().children())
    async with asyncio.timeout(120):
        async with stdio_client(server) as (read, write):
            async with ClientSession(read, write) as session:
                init = await session.initialize()
                assert (init.server_info.name, init.server_info.version) == ("vibemol", "0.12.1")
                [process] = set(psutil.Process().children()) - before
                children = process.children(recursive=True)
                profiles = [Path(arg.split("=", 1)[1]) for child in children for arg in child.cmdline()
                            if arg.startswith("--user-data-dir=")]
                if "--offline" in args:
                    assert children == []
                else:
                    assert profiles and all(p.is_dir() for p in profiles)
                yield session
                if "--offline" in args:
                    assert not process.children(recursive=True)
        _, alive = psutil.wait_procs([process, *children], timeout=5)
        assert not alive, [(p.pid, p.name()) for p in alive]
        assert not any(p.exists() for p in profiles)


async def call(session, name, *, error=None, **args):
    response = await session.call_tool(name, args)
    assert response.is_error == bool(error), (name, str(response.structured_content)[:500])
    if error:
        assert response.structured_content["code"] == error, response.structured_content
    assert json.loads(response.content[-1].text) == response.structured_content
    return response


def test_registry_and_rendering(app_url, tmp_path):
    async def exercise():
        async with client("--url", app_url, "--root", str(WATER.parent), "--root", str(tmp_path)) as session:
            tools = {t.name: t for t in (await session.list_tools()).tools}
            assert len(COMMANDS) == 68
            assert len(tools) == 72
            assert set(tools) == {d["id"].replace(".", "_") for d in COMMANDS} | {
                "local_open_files", "local_save_export", "results_check", "results_summary",
            }
            for d in COMMANDS:
                tool = tools[d["id"].replace(".", "_")]
                assert tool.input_schema == d["params"]
                assert tool.annotations.read_only_hint == (not d["mutates"])
                assert tool.annotations.destructive_hint == (d["undo"] == "reset")
                assert tool.annotations.open_world_hint == (d["id"] == "files.importPubChem")
                assert tool.annotations.idempotent_hint is None
            await call(session, "structure_export", error="failed")
            await call(session, "view_snapshot", width=99999, error="invalid-params")
            await call(session, "local_open_files", paths=[str(WATER)])
            atoms = (await call(session, "edit_context")).structured_content["atoms"]
            pair = [atom["id"] for atom in atoms[:2]]
            measured = (await call(session, "measure_value", atomIds=pair)).structured_content
            assert measured["type"] == "distance" and measured["atomIds"] == pair
            assert measured["value"] == pytest.approx(math.dist(*(atom["position"] for atom in atoms[:2])),
                                                     rel=1e-9, abs=1e-12)
            assert not (await call(session, "measure_list")).structured_content["entries"]
            outside = await call(session, "local_open_files", paths=[str(ROOT / "README.md")], error="server-error")
            assert str(tmp_path) in outside.structured_content["message"]
            description = (await call(session, "results_describe")).structured_content
            assert description["version"] == 2 and len(description["states"]) == 1
            orbitals = (await call(session, "orbitals_list")).structured_content
            assert orbitals["orbitals"][0]["index"] == 1
            await call(session, "orbitals_show", indices=[1])
            snap = await call(session, "view_snapshot", width=640, height=480)
            image, text = snap.content
            assert image.type == "image" and image.mime_type == "image/png"
            assert "dataBase64" not in text.text
            targets = (await call(session, "figure_targets")).structured_content["targets"]
            panels = [{"id": targets[0]["id"]}]
            png = await call(session, "figure_export", targets=panels, width=320, format="png")
            assert png.content[0].mime_type == "image/png"
            assert b64decode(png.content[0].data, validate=True).startswith(b"\x89PNG\r\n\x1a\n")
            svg = await call(session, "figure_export", targets=panels, width=320, format="svg")
            assert svg.structured_content["mime"] == "image/svg+xml"
            assert len(svg.content) == 1 and "local_save_export" in svg.content[0].text
            assert "dataBase64" not in svg.structured_content
            for tool, args, file in [
                ("view_snapshot", {"width": 320, "height": 240}, "image.png"),
                ("structure_export", {}, "water.json"),
                ("figure_export", {"format": "svg", "targets": panels, "width": 320}, "figure.svg"),
            ]:
                output = tmp_path / file
                save = dict(tool=tool, arguments=args, path=str(output))
                saved = (await call(session, "local_save_export", **save)).structured_content
                assert saved["bytes"] == output.stat().st_size > 0 and saved["path"] == str(output)
                if tool == "structure_export":
                    assert "volume" in json.loads(output.read_text())
                else:
                    assert saved["width"] == 320 and saved["height"] > 0
                await call(session, "local_save_export", **save, error="server-error")
            assert (tmp_path/"image.png").read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
            assert "<svg" in (tmp_path/"figure.svg").read_text()
            await call(session, "local_save_export", **save, overwrite=True)
            await call(session, "local_save_export", tool="build_apply", arguments={},
                       path=str(tmp_path / "bad"), error="server-error")
            assert not (tmp_path / "bad").exists()
            return image.data

    data = asyncio.run(exercise())
    with sync_playwright() as driver:
        decoder = driver.chromium.launch()
        pixels = decoder.new_page().evaluate("""async data => {
        const image = new Image();
        image.src = 'data:image/png;base64,' + data;
        await image.decode();
        const {width, height} = image;
        const canvas = document.createElement('canvas');
        canvas.width = width; canvas.height = height;
        const ctx = canvas.getContext('2d');
        ctx.drawImage(image, 0, 0);
        const bytes = ctx.getImageData(0, 0, width, height).data;
        const rgba = new Uint32Array(bytes.buffer);
        return [width, height, rgba.filter(x => x !== rgba[0]).length];
        }""", data)
        decoder.close()
    assert pixels[:2] == [640, 480] and pixels[2] > 0, pixels


def test_scene_colours(app_url, tmp_path):
    async def exercise():
        async with client("--url", app_url, "--root", str(tmp_path)) as session:
            async def value(name, **args):
                return (await call(session, name, **args)).structured_content

            await value("files_load", files=[
                {"name": f"carbon-{i}.xyz", "text": f"1\ncarbon\nC {i} 0 0\n"} for i in (0, 3)
            ], options={"units": "angstrom"})
            a, b = (await value("scene_list"))["scenes"]
            first = await value("scene_look", key=a["key"])
            shown = await value("scene_setVisible", key=b["key"], visible=True)
            assert shown["visible"] and all(s["visible"] for s in (await value("scene_list"))["scenes"])
            layer = await value("scene_setLook", key=b["key"], elementColors=[{"element": "C", "color": "#00ff00"}])
            assert layer == await value("scene_look", key=b["key"])
            assert layer["elements"][0]["color"] == "#00ff00"
            assert first == await value("scene_look", key=a["key"])
            assert (await value("history_undo"))["label"] == "Appearance"
            assert (await value("scene_look", key=b["key"]))["elements"] == first["elements"]

    asyncio.run(exercise())


def test_incompatible_version(tmp_path):
    (tmp_path / "index.html").write_text("""<script>
        window.VibeMolCommands = {
            list: () => [{id:'app.info'}],
            run: async () => ({ok:true,value:{appVersion:'stub',commandVersion:2}})
        };
    </script>""")
    with run_http_server(tmp_path) as url:
        p = subprocess.run(["vibemol-mcp", "--url", url], capture_output=True, text=True, timeout=45)
    assert p.returncode and not p.stdout
    assert "commandVersion 2" in p.stderr and "commandVersion 1" in p.stderr, p.stderr


def test_build_undo_and_units(app_url, tmp_path):
    async def exercise():
        async with client("--url", app_url, "--root", str(tmp_path)) as session:
            async def atoms():
                data = (await call(session, "structure_export")).structured_content
                return json.loads(data["value"])["volume"]["atoms"]

            await call(session, "edit_enter", tool="build")
            carbon = dict(operation="placeAtom", element="C", position=[0, 0, 0],
                          system={"new": True}, hydrogens="preserve", warnings="allow")
            await call(session, "build_validate", **carbon)
            assert (await call(session, "history_state")).structured_content["undo"] == 0
            context = (await call(session, "build_apply", **carbon)).structured_content["context"]
            assert len(await atoms()) == 1
            grow = dict(operation="growAtom", element="F", anchor={"kind": "labels", "labels": ["C1"]},
                        system={k: context[k] for k in ("systemId", "fingerprint")},
                        direction=[1, 0, 0], bondOrder=1, attachPolicy="append",
                        hydrogens="preserve", warnings="allow")
            await call(session, "build_validate", **grow)
            await call(session, "build_apply", **grow)
            assert len(await atoms()) == 2
            await call(session, "history_undo")
            assert len(await atoms()) == 1

            async def adjusted(request, formula, count):
                inputs = dict(request, hydrogens="adjust", warnings="allow")
                for name in ("build_validate", "build_apply"):
                    result = (await call(session, name, **inputs)).structured_content
                    assert result["value"]["summary"] == dict(atoms=count, formula=formula, charge=0)
                return {k: result["context"][k] for k in ("systemId", "fingerprint")}

            methane = await adjusted(carbon, "CH4", 5)
            ethane = await adjusted(dict(operation="replaceHydrogen", system=methane, element="C",
                                         anchor=grow["anchor"], hydrogen=dict(kind="labels", labels=["H1"]),
                                         bondOrder=1), "C2H6", 8)
            oxygen = dict(operation="growAtom", system=ethane, element="O", anchor=dict(kind="labels", labels=["C2"]),
                          bondOrder=1, attachPolicy="smart", hydrogens="adjust", warnings="allow")
            for name in ("build_validate", "build_apply"):
                error = (await call(session, name, error="rejected", **oxygen)).structured_content
                assert error["message"] == "Missing required fields: direction (or position)."
                assert error["details"]["code"] == "INVALID_REQUEST"
            await adjusted(dict(oxygen, direction=[-1, 1, 1]), "C2H6O", 9)
            assert sorted(a["Z"] for a in await atoms()) == [1]*6 + [6, 6, 8]
            xyz = tmp_path / "water.xyz"
            xyz.write_text("3\nBohr\nO 0 0 0\nH 1.8 0 0\nH -0.45 1.75 0\n")
            for mode in ("bohr", "prompt"):
                receipt = (await call(session, "local_open_files", paths=[str(xyz)],
                                      options={"units": mode, "clearFirst": True})).structured_content
                if mode == "bohr":
                    assert "dialog" not in receipt
                    assert receipt["xyzUnits"][0]["converted"]
                    atoms_now = (await call(session, "edit_context")).structured_content["atoms"]
                    assert atoms_now[1]["position"][0] == pytest.approx(1.8 * 0.529177210903, rel=1e-9, abs=1e-12)
                else:
                    assert receipt["dialog"]["type"] == "confirm"
                    assert xyz.name in receipt["dialog"]["message"]
                    assert not receipt["xyzUnits"][0]["converted"]
    asyncio.run(exercise())


def test_offline_stdio(tmp_path):
    water = tmp_path / WATER.name
    water.write_bytes(WATER.read_bytes())
    async def exercise():
        async with client("--offline", "--root", str(tmp_path)) as session:
            tools = (await session.list_tools()).tools
            assert {t.name for t in tools} == {"results_check", "results_summary"}
            assert all(t.annotations.read_only_hint and not t.annotations.open_world_hint for t in tools)
            checked = await call(session, "results_check", path=water.name, mode="interactive")
            assert checked.structured_content["conforms"]
            summary = await call(session, "results_summary", path=water.name)
            assert summary.structured_content["states"][0]["label"] == "SCF"
            await call(session, "results_check", path=str(WATER), error="server-error")
    asyncio.run(exercise())


@pytest.mark.skipif(sys.platform == "win32", reason="POSIX signals with an open stdin")
@pytest.mark.parametrize("sig", [signal.SIGINT, signal.SIGTERM])
def test_signal_shutdown(app_url, sig):
    # Keep stdin open throughout. EOF must not mask a missing signal handler.
    with subprocess.Popen(["vibemol-mcp", "--url", app_url], text=True,
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as proc:
        try:
            request = {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {
                "protocolVersion": "2025-11-25", "clientInfo": {"name": "shutdown", "version": "1"},
                "capabilities": {},
            }}
            proc.stdin.write(json.dumps(request) + "\n")
            proc.stdin.flush()
            with selectors.DefaultSelector() as poll:
                poll.register(proc.stdout, selectors.EVENT_READ)
                assert poll.select(timeout=45), "No initialize response"
            assert json.loads(proc.stdout.readline())["result"]["serverInfo"]["name"] == "vibemol"
            proc.stdin.write(json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}) + "\n")
            proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": 2, "method": "tools/call",
                                         "params": {"name": "app_info", "arguments": {}}}) + "\n")
            proc.stdin.flush()
            with selectors.DefaultSelector() as poll:
                poll.register(proc.stdout, selectors.EVENT_READ)
                assert poll.select(timeout=20), "No tool reply"
            response = json.loads(proc.stdout.readline())
            assert response["id"] == 2 and response["result"]["structuredContent"]["commandVersion"] == 1
            children = psutil.Process(proc.pid).children(recursive=True)
            profiles = [Path(arg.split("=", 1)[1]) for child in children for arg in child.cmdline()
                        if arg.startswith("--user-data-dir=")]
            assert profiles
            start = time.monotonic()
            proc.send_signal(sig)
            assert proc.wait(timeout=5) == 128 + sig
            elapsed = time.monotonic() - start
            print(sig.name, "shutdown", elapsed, "load", os.getloadavg()[0])
            assert elapsed <= 5
            _, alive = psutil.wait_procs(children, timeout=5)
            assert not alive, [(p.pid, p.name()) for p in alive]
            assert not any(p.exists() for p in profiles)
        finally:
            if proc.poll() is None:
                proc.stdin.close()
                proc.wait(timeout=10)


def test_check_and_missing_browser(app_url, tmp_path):
    def check(*args, missing=False):
        env = os.environ.copy()
        if missing:
            env["PLAYWRIGHT_BROWSERS_PATH"] = str(tmp_path / "no-browsers")
        proc = subprocess.run(["vibemol-mcp", "--check", "--url", app_url, *args],
                              env=env, text=True, capture_output=True, timeout=45)
        assert not proc.stdout and len(proc.stderr.splitlines()) == 1, proc
        return proc

    offline = check("--offline", missing=True)
    assert offline.returncode == 0 and "results_check, results_summary" in offline.stderr
    online = check()
    assert online.returncode == 0, online.stderr
    for version in (offline.stderr, online.stderr):
        assert "vibemol-widget 0.12.1" in version and "mcp 2." in version and "Playwright " in version
    for item in ("Chromium", app_url, "VibeMol ", "commandVersion 1", "68 commands", "50 catalog entries"):
        assert item in online.stderr
    missing = check(missing=True)
    assert missing.returncode != 0 and "--offline" in missing.stderr
    assert "python -m playwright install chromium" in missing.stderr and "--channel chrome" in missing.stderr


def test_closed_page_recovers(app_url):
    from vibemol.mcp.browser import Browser

    async def exercise():
        browser = Browser(app_url, (1024, 768))
        try:
            await browser.start()
            await browser.page.close()
            result = await browser.run("app.info", {})
            assert result == {"ok": True, "value": browser.info} and browser.reset
        finally:
            await browser.close()
    asyncio.run(exercise())
