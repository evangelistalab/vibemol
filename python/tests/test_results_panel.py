"""Browser contracts for Results files and shared history."""

from hashlib import sha256
import json
from math import hypot
from pathlib import Path

import pytest

from assertion_contract import numbers_close


FIXTURES = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "results"
CYCLOPROPENE = FIXTURES / "cyclopropene_sa2cas43.vibemol.json"
PREVIOUS_FILE = "preload-water.xyz"
PREVIOUS_XYZ = "3\nHistory boundary probe\nO 0 0 0\nH 0.96 0 0\nH -0.24 0.93 0\n"
EARLIER_VECTOR = {"name": "Pre-load vectors", "color": "#228844", "vector": [0, 1, 0], "scale": 1}
EMPTY_HISTORY = {"undo": 0, "redo": 0, "nextUndo": None, "nextRedo": None}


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


def open_results(page):
    if page.locator("body").evaluate("body => body.classList.contains('vm-workbench')"):
        page.locator("#workbenchPanelsBtn").click()
        page.get_by_role("menuitemcheckbox", name="Results", exact=True).click()
    else:
        page.locator("#resultsPanelBtn").click()
    panel = page.locator("#resultsPanel")
    panel.wait_for(state="visible")
    return panel


def test_legacy_widget_file_has_one_transition_in_the_panel(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    value(page, "files.load", files=[{"name": PREVIOUS_FILE, "text": PREVIOUS_XYZ}])
    compare("Results is hidden for an ordinary XYZ", page.locator("#resultsPanelBtn").is_visible(), False)
    document = json.loads(CYCLOPROPENE.read_text())
    compare("legacy file's pairs before loading",
            [(row["from"], row["to"]) for row in document["transitions"]], [(0, 0), (0, 1), (1, 1)])
    receipt = value(page, "files.load", files=[{"name": CYCLOPROPENE.name, "text": CYCLOPROPENE.read_text()}])
    compare("file-load diagonal warnings", receipt["warnings"], [
        {"code": "ignored-self-transition", "path": "$.transitions[0]", "filename": CYCLOPROPENE.name},
        {"code": "ignored-self-transition", "path": "$.transitions[2]", "filename": CYCLOPROPENE.name},
    ])
    result = value(page, "results.describe")
    compare("legacy file's surviving transition", [(row["from"], row["to"]) for row in result["transitions"]], [(0, 1)])
    compare("legacy state dipoles are retained", [row["dipole"] for row in result["states"]],
            [row["dipole"] for row in document["states"]])
    panel = open_results(page)
    transitions = panel.get_by_role("table", name="Transitions")
    compare("the panel shows just one transition", transitions.locator("tbody tr th").all_text_contents(), ["S0 → S1"])
    compare("the panel offers just one transition dipole", transitions.get_by_role("checkbox").count(), 1)


@pytest.mark.parametrize("route", ["append", "drop"])
def test_results_panel_undo_stops_at_load(page, app_url, route):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    value(page, "files.load", files=[{"name": PREVIOUS_FILE, "text": PREVIOUS_XYZ}])
    value(page, "vectors.setAtoms", name=EARLIER_VECTOR["name"], color=EARLIER_VECTOR["color"],
          scale=EARLIER_VECTOR["scale"], values=[[0, 1, 0]] * 3)
    compare("user vector creation adds one Undo step", value(page, "history.state"),
            {**EMPTY_HISTORY, "undo": 1, "nextUndo": "Vectors"})
    earlier = sources(page)[PREVIOUS_FILE]

    load_results_via(page, CYCLOPROPENE, route)
    compare(f"{route} clears both stacks", value(page, "history.state"), EMPTY_HISTORY)
    panel = open_results(page)
    labels = ["S1 forces", "S0 forces", "S0 → S1 transition dipole"]
    controls = [panel.get_by_role("checkbox", name=label, exact=True) for label in labels]
    for visible in (True, False):
        for label, control in zip(labels, controls):
            control.set_checked(visible)
            compare(f"{label} switch", control.is_checked(), visible)
            compare(f"{label} switch leaves history empty", value(page, "history.state"), EMPTY_HISTORY)

    controls[0].check()
    compare("showing an existing Results set leaves history empty", value(page, "history.state"), EMPTY_HISTORY)
    sets_before_undo = value(page, "vectors.list")["sets"]
    compare("three Results sets and their visibility", [(row["name"], row["visible"]) for row in sets_before_undo],
            [("S1 forces", True), ("S0 forces", False), ("S0→S1 transition dipole", False)])
    before_undo = session(page)

    compare("undo stops at the file load", history_key(page), "Nothing to undo.")
    compare("earlier scene's user vectors after Undo", sources(page)[PREVIOUS_FILE], earlier)
    compare("Results sets and visibility after Undo", value(page, "vectors.list")["sets"], sets_before_undo)
    compare("Results checkbox visibility after Undo", [control.is_checked() for control in controls],
            [True, False, False])
    after_undo = session(page)
    compare("all volumes at the file boundary", digest(after_undo["sources"]), digest(before_undo["sources"]))
    compare("scientific data at the file boundary", digest(after_undo["buffers"]), digest(before_undo["buffers"]))
    compare("redo stops at the file load", history_key(page, redo=True), "Nothing to redo.")


def compare_number(case, actual, expected, *, relative=1e-12):
    passed = numbers_close(actual, expected, rel_tol=relative, abs_tol=0)
    print("[results-panel] " + json.dumps({"case": case, "actual": actual, "expected": expected,
                                         "relative": relative, "passed": passed}), flush=True)
    assert passed, (case, actual, expected)


def camera(page):
    return page.evaluate("() => VibeMolTesting.getCameraSnapshot()")


def compare_camera(page, expected):
    actual = camera(page)
    for field in ("mode", "controlsEnabled"):
        compare(f"camera {field}", actual[field], expected[field])
    for field in ("camera", "target", "up"):
        for axis in "xyz":
            observed, wanted = actual[field][axis], expected[field][axis]
            print("[results-panel] " + json.dumps({"case": f"camera {field}.{axis}",
                                                 "actual": observed, "expected": wanted}), flush=True)
            assert numbers_close(observed, wanted), (field, axis, observed, wanted)


def set_by_name(page, name):
    return next(row for row in value(page, "vectors.list")["sets"] if row["name"] == name)


def test_panel_and_commands_share_vectors_and_preserve_view(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    load_results_via(page, CYCLOPROPENE, "replace")
    view = camera(page)
    panel = open_results(page)
    doc = json.loads(CYCLOPROPENE.read_text())
    rows = panel.get_by_role("table", name="States").locator("tbody tr")
    compare("root labels", rows.locator("th").all_text_contents(), ["S0", "S1"])
    compare("displayed energies", [float(rows.nth(i).locator("td").nth(0).inner_text()) for i in range(2)],
            [state["energy"] for state in doc["states"]])
    transition = panel.get_by_role("table", name="Transitions").locator("tbody tr")
    delta = (doc["states"][1]["energy"] - doc["states"][0]["energy"]) * 27.211386245988
    compare_number("state excitation in eV", float(rows.nth(1).locator("td").nth(1).inner_text()), delta)
    compare_number("transition excitation in eV", float(transition.locator("td").nth(0).inner_text()), delta)
    compare_number("transition wavelength in nm", float(transition.locator("td").nth(1).inner_text()),
                   1239.8419843320026 / delta)
    compare("oscillator strength to six decimals", round(float(transition.locator("td").nth(2).inner_text()), 6),
            0.278215)

    s1 = panel.get_by_role("checkbox", name="S1 forces", exact=True)
    s1.check()
    compare("initial Results toggle leaves history empty", value(page, "history.state"), EMPTY_HISTORY)
    vectors = value(page, "vectors.list")
    compare("force atom alignment", vectors["atomicNumbers"], doc["structure"]["atomicNumbers"])
    before = set_by_name(page, "S1 forces")
    compare("exact negative gradient", before["values"], [[-component for component in row]
                                                          for row in doc["states"][1]["gradient"]])
    maximum = max(hypot(*row) for state in doc["states"] for row in state["gradient"])
    compare_number("whole-file force scale", before["scale"], 1 / maximum)
    s1.uncheck()
    compare("hidden set is retained", set_by_name(page, "S1 forces"), {**before, "visible": False})
    compare("show uses the same readback", value(page, "results.show", quantity="forces", state=1),
            value(page, "results.describe"))
    compare("command updates the checkbox", s1.is_checked(), True)
    page.get_by_role("button", name="Hide S1 forces", exact=True).click()
    compare("outliner updates the checkbox", s1.is_checked(), False)
    s1.check()
    compare("panel, outliner and results.show leave history empty", value(page, "history.state"), EMPTY_HISTORY)
    value(page, "results.hide", quantity="forces", state=1)
    compare("results.hide updates the checkbox", s1.is_checked(), False)
    compare("results.hide leaves history empty", value(page, "history.state"), EMPTY_HISTORY)
    s1.check()
    compare("showing S1 again leaves history empty", value(page, "history.state"), EMPTY_HISTORY)
    compare("Results display leaves nothing to undo", history_key(page), "Nothing to undo.")
    compare("S1 forces and visibility after Undo", set_by_name(page, "S1 forces"), before)
    compare("S1 forces checkbox stays on after Undo", s1.is_checked(), True)
    compare("Results display leaves nothing to redo", history_key(page, redo=True), "Nothing to redo.")
    panel.get_by_role("checkbox", name="S0 forces", exact=True).check()
    compare("S0 leaves S1 unchanged", set_by_name(page, "S1 forces"), before)
    panel.get_by_role("checkbox", name="S0 → S1 transition dipole", exact=True).check()
    arrow = set_by_name(page, "S0→S1 transition dipole")
    compare("transition anchor and heads", [arrow["anchor"], arrow["heads"]], ["centerOfMass", "both"])
    compare_number("transition length", arrow["drawnMaxLengthAngstrom"], 2.4)
    shown = value(page, "view.snapshot", width=320, height=240)
    value(page, "results.hide", quantity="transitionDipole", **{"from": 0, "to": 1})
    value(page, "vectors.hide")
    hidden = value(page, "view.snapshot", width=320, height=240)
    compare("snapshot format and dimensions", [shown["mime"], shown["width"], shown["height"]],
            ["image/png", 320, 240])
    compare("shown vectors change PNG pixels", shown["dataBase64"] != hidden["dataBase64"], True)
    value(page, "vectors.show")
    saved = value(page, "session.export")
    compare_camera(page, view)
    value(page, "session.import", text=saved)
    if not panel.is_visible():
        open_results(page)
    compare("restored force and transition switches", panel.locator("input:checked").count(), 3)


def test_charged_dipole_and_name_collisions_are_atomic(page, app_url):
    page.goto(app_url + "?appearanceStudy=1&qa=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    load_results_via(page, FIXTURES / "valid" / "charged.json", "replace")
    panel = open_results(page)
    dipole = panel.get_by_role("checkbox", name="D0 dipole", exact=True)
    compare("charged dipole is disabled", dipole.is_disabled(), True)
    compare("origin-dependent dipole tooltip", dipole.locator("..").get_attribute("title"),
            "State dipoles depend on the origin for charged structures.")
    page.wait_for_function("() => window.__vmqa?.decodedSession")
    for params, code in [({"quantity": "dipole", "state": 0}, "not-available"),
                         ({"quantity": "forces", "state": 42}, "invalid-params"),
                         ({"quantity": "energy", "state": 0}, "invalid-params")]:
        observed = page.evaluate("""async input => {
          await __vmqa.settle();
          const before = await __vmqa.decodedSession();
          const result = await VibeMolCommands.run('results.show', input);
          return {before, result, after: await __vmqa.decodedSession()};
        }""", params)
        result = observed["result"]
        compare("atomic refused request " + str(params), [result["ok"], result["error"]["code"]], [False, code])
        before, after = observed["before"], observed["after"]
        if before != after:
            for key in sorted(before.keys() | after.keys()):
                if before.get(key) != after.get(key):
                    print("[results-panel] " + json.dumps({"changedSessionKey": key, "before": before.get(key),
                                                          "after": after.get(key)}), flush=True)
        compare("refusal preserves the session", digest(after), digest(before))

    name = "D0→D1 transition dipole"
    value(page, "vectors.setArrow", name=name, vector=[0, 1, 0], scale=1, color="#0000FF")
    before = value(page, "vectors.list")
    control = panel.get_by_role("checkbox", name="D0 → D1 transition dipole", exact=True)
    compare("charged transition remains available", control.is_enabled(), True)
    control.click()
    compare("collision message", panel.get_by_role("status").inner_text(),
            "a different vector set already has this name")
    compare("collision leaves the switch off", control.is_checked(), False)
    refusal = command(page, "results.show", quantity="transitionDipole", **{"from": 0, "to": 1})
    compare("collision command envelope", [refusal["error"]["code"], refusal["error"]["details"]["path"],
                                           refusal["error"]["message"]],
            ["invalid-params", "name", "a different vector set already has this name"])
    compare("collision preserves vector state", value(page, "vectors.list"), before)
    value(page, "vectors.remove", name=name)
    control.check()
    compare("a charged transition is drawn", set_by_name(page, name)["visible"], True)


def test_results_opens_existing_frequencies_panel(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    load_results_via(page, FIXTURES / "water_rhf_ccpvdz.vibemol.json", "replace")
    panel = open_results(page)
    panel.get_by_role("button", name="Open Frequencies").click()
    compare("existing Frequencies panel opened", page.locator("#vibrationPanel").is_visible(), True)
    compare("Results closes before opening Frequencies", panel.is_visible(), False)
