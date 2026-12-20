"""Local file boundaries and agreement with the Results kit."""

import json
from pathlib import Path
import subprocess
import sys
from unittest.mock import AsyncMock
import asyncio

import pytest

pytest.importorskip("mcp")
pytest.importorskip("playwright")

from vibemol.mcp import local
from vibemol.mcp.tools import registry_tools

ROOT = Path(__file__).resolve().parents[2]
WATER = ROOT / "tests/fixtures/results/v2/documents/forte2-water-analysis.vibemol.json"


def test_roots(tmp_path):
    root = tmp_path / "allowed"
    root.mkdir()
    inside = root / "ok.txt"
    outside = tmp_path / "other.txt"
    inside.write_text("ok")
    outside.write_text("outside")
    (root / "link").symlink_to(outside)
    (root / "sub").symlink_to(tmp_path, target_is_directory=True)
    tools = local.LocalTools([root], None)
    assert tools.resolve("ok.txt") == inside
    assert tools.resolve(inside) == inside
    for path in [outside, "../other.txt", "link", "sub/write.txt"]:
        with pytest.raises(ValueError, match="allowed roots") as exc:
            tools.resolve(path, output=True)
        assert str(root) in str(exc.value)
    other = tmp_path / "another"
    other.mkdir()
    assert local.LocalTools([root, other], None).resolve(other/"new", output=True) == other/"new"


def test_files_and_size_limit(tmp_path, monkeypatch):
    tools = local.LocalTools([tmp_path], None)
    (tmp_path / "a.xyz").write_text("H 0 0 0")
    (tmp_path / "b.bin").write_bytes(b"\xff\0")
    text, binary = tools.files(["a.xyz", "b.bin"])
    assert text["text"] == "H 0 0 0" and binary["base64"] == "/wA="
    assert local.MAX_BYTES == 50_000_000
    monkeypatch.setattr(local, "MAX_BYTES", 8)
    with pytest.raises(ValueError, match="50 MB"):
        tools.files(["a.xyz", "b.bin"])


@pytest.mark.parametrize("profile", ["kit", "browser-core", "browser"])
@pytest.mark.parametrize("malformed", [False, True])
def test_check_matches_cli(tmp_path, malformed, profile):
    tools = local.LocalTools([tmp_path], None)
    path = tmp_path / "water.json"
    path.write_text("{" if malformed else WATER.read_text())
    cli = subprocess.run([sys.executable, "-m", "vibemol.results", "check", "--json", "--profile",
                          profile, str(path)], capture_output=True, text=True)
    assert cli.returncode == int(malformed)
    reply = asyncio.run(tools.call("results_check", {"path": str(path), "profile": profile}, None))
    assert reply == {"ok": True, "value": json.loads(cli.stdout)}


def test_summary():
    doc = json.loads(WATER.read_text())
    summary = local.summary(WATER)
    assert summary["states"][0]["energies"] == doc["states"][0]["energies"]
    assert summary["transitions"] == []
    assert summary["orbitalSets"][0]["occupations"] == doc["orbitals"]["sets"][0]["occupations"]
    assert "coefficients" not in summary["orbitalSets"][0]
    assert summary["blockRevisions"] == {"properties.entries": 1}
    assert summary["properties"] == doc["properties"]


def test_save_is_read_only_and_refusals_never_write(tmp_path):
    commands, _ = registry_tools(json.loads((ROOT / "tests/unit/fixtures/command-inventory.json").read_text()))
    tools = local.LocalTools([tmp_path], commands)
    browser = AsyncMock()
    args = {"tool": "build_apply", "arguments": {}, "path": "out"}
    with pytest.raises(ValueError):
        asyncio.run(tools.call("local_save_export", args, browser))
    browser.run.assert_not_called()
    error = {"ok": False, "error": {"code": "failed", "message": "empty"}}
    browser.run.return_value = error
    args["tool"] = "structure_export"
    assert asyncio.run(tools.call("local_save_export", args, browser)) == error
    assert not (tmp_path / "out").exists()
    local.save(tmp_path / "out", {"test": True}, False)
    assert json.loads((tmp_path / "out").read_text()) == {"test": True}
