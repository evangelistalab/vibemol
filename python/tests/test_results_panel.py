"""Browser contracts for Results files and their Edit history."""

from hashlib import sha256
import json
from pathlib import Path

import pytest


FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "results"
CYCLOPROPENE = FIXTURES / "cyclopropene_sa2cas43.vibemol.json"
PREVIOUS_FILE = "preload-water.xyz"
PREVIOUS_XYZ = "3\nHistory boundary probe\nO 0 0 0\nH 0.96 0 0\nH -0.24 0.93 0\n"
EARLIER_VECTOR = {"name": "Pre-load vectors", "color": "#228844", "vector": [0, 1, 0], "scale": 1}


def compare(case, actual, expected):
    print("[results-panel] " + json.dumps({"case": case, "actual": actual, "expected": expected}), flush=True)
    assert actual == expected, (case, actual, expected)


def command(page, name, /, **params):
    return page.evaluate("([name, params]) => VibeMolCommands.run(name, params)", [name, params])


def value(page, name, /, **params):
    result = command(page, name, **params)
    assert result["ok"], (name, params, result)
    return result["value"]


def session(page):
    return json.loads(value(page, "session.export"))


def sources(page):
    return {entry["name"]: entry["volume"] for entry in session(page)["sources"]}


def digest(value_):
    return sha256(json.dumps(value_, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def history_key(page, *, redo=False):
    page.locator("#canvas").focus()
    page.keyboard.press("ControlOrMeta+Shift+z" if redo else "ControlOrMeta+z")
    return page.locator("#hint").text_content().strip()


def seed_history(page):
    value(page, "files.load", files=[{"name": PREVIOUS_FILE, "text": PREVIOUS_XYZ}])
    value(page, "vectors.setArrow", **EARLIER_VECTOR)
    value(page, "vectors.setArrow", **{**EARLIER_VECTOR, "name": "Undone before loading"})
    compare("seed Redo before the load", history_key(page), "Undo: Vectors")
    expected = sources(page)[PREVIOUS_FILE]
    compare("earlier vectors at the boundary", [row["name"] for row in expected["arrows"]["items"]],
            [EARLIER_VECTOR["name"]])
    return expected


def load_results_via(page, path, route):
    if route == "picker":
        page.locator("#fileInput").set_input_files(path)
    elif route == "drop":
        page.evaluate("""file => {
          const transfer = new DataTransfer();
          transfer.items.add(new File([file.text], file.name));
          document.getElementById('canvas').dispatchEvent(new DragEvent('drop', {
            bubbles: true, cancelable: true, dataTransfer: transfer,
          }));
        }""", {"name": path.name, "text": path.read_text()})
    else:
        parameters = {"files": [{"name": path.name, "text": path.read_text()}]}
        if route == "append":
            parameters["options"] = {"clearFirst": False}
        value(page, "files.load", **parameters)

    page.wait_for_function("""async name => {
      const result = await VibeMolCommands.run('vectors.list');
      return result.ok && result.value.structure.name === name;
    }""", arg=path.name)


@pytest.mark.parametrize("route", ["append", "drop", "picker", "replace"])
def test_results_file_load_starts_new_history(page, app_url, route):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    earlier = seed_history(page)
    load_results_via(page, CYCLOPROPENE, route)
    expected = sources(page)
    compare("loaded orbital count", value(page, "results.describe")["orbitalCount"], 62)
    compare("earlier scene after loading", expected.get(PREVIOUS_FILE), None if route == "replace" else earlier)
    expected_buffers = session(page)["buffers"]

    for redo in (False, True):
        action = "redo" if redo else "undo"
        compare(f"{route} clears {action}", history_key(page, redo=redo), f"Nothing to {action}.")
        updated = session(page)
        compare(f"{route} preserves structures and vector sets after {action}",
                digest({entry["name"]: entry["volume"] for entry in updated["sources"]}), digest(expected))
        compare(f"{route} preserves scientific buffers after {action}",
                digest(updated["buffers"]), digest(expected_buffers))
