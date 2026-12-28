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


def exact(locator):
    """The stored number behind a rounded one: its tooltip, or its text when rounding changed nothing."""
    number = locator.locator("span").first if locator.locator("span").count() else locator
    return float(number.get_attribute("title") or number.inner_text())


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
    energies = [rows.nth(i).locator("td").nth(0) for i in range(2)]
    compare("displayed energies", [cell.inner_text() for cell in energies],
            [f"{state['energy']:.8f}" for state in doc["states"]])
    compare("exact energies on hover", [exact(cell) for cell in energies], [state["energy"] for state in doc["states"]])
    transition = panel.get_by_role("table", name="Transitions").locator("tbody tr")
    delta = (doc["states"][1]["energy"] - doc["states"][0]["energy"]) * 27.211386245988
    compare_number("state excitation in eV", exact(rows.nth(1).locator("td").nth(1)), delta)
    compare_number("transition excitation in eV", exact(transition.locator("td").nth(0)), delta)
    compare_number("transition wavelength in nm", exact(transition.locator("td").nth(1)),
                   1239.8419843320026 / delta)
    compare("oscillator strength to six decimals", round(exact(transition.locator("td").nth(2)), 6), 0.278215)
    compare("rounded transition", transition.locator("td").all_inner_texts()[:3],
            [f"{delta:.4f}", f"{1239.8419843320026 / delta:.2f}", "0.2782"])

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


V2_FIXTURES = FIXTURES / "v2"


def open_v2_document(page, name, document=None):
    if document is None:
        document = json.loads((V2_FIXTURES / "documents" / f"{name}.vibemol.json").read_text())
    filename = f"{name}.vibemol.json"
    receipt = value(page, "files.load", files=[{"name": filename, "text": json.dumps(document)}])
    description = value(page, "results.describe")
    compare(f"{name} format", description["version"], 2)
    compare(f"{name} load diagnostics", receipt.get("warnings", []),
            [{**row, "filename": filename} for row in description["report"]["diagnostics"]])
    return document, description


@pytest.mark.parametrize("name", ["water-scf-example", "forte2-cyclopropene-sa2"])
def test_v2_results_load_panel_and_session(page, app_url, name):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    document, first = open_v2_document(page, name)
    panel = open_results(page)
    compare("v2 stages", [stage["id"] for stage in first["stages"]],
            [stage["id"] for stage in document.get("stages", [])])
    compare("v2 state energies", [state["energy"] for state in first["states"]],
            [state["energy"] for state in document.get("states", [])])
    compare("v2 stage text and report details", panel.locator("summary").first.is_visible(), True)
    for row, state in zip(panel.get_by_role("table", name="States").locator("tbody tr").all(),
                          document.get("states", []), strict=True):
        if state.get("energies"):
            details = row.get_by_text("Energy records", exact=True)
            details.click()
            compare("display record label", row.locator("li").filter(has_text=" · display").count(), 1)
    compare("v2 listed transitions", [(item["from"], item["to"]) for item in first["transitions"]],
            [(item["from"], item["to"]) for item in document.get("transitions", [])])
    orbitals = value(page, "orbitals.list")["orbitals"]
    compare("v2 listed orbitals", len(orbitals), first["orbitalCount"])
    compare("v2 set and row identities", [(item["set"], item["row"]) for item in orbitals],
            [(item["id"], row) for item in document["orbitals"]["sets"] for row in range(len(item["energies"]))])
    shown = value(page, "orbitals.show", indices=[1])
    compare("one v2 orbital is rendered", shown["visibleIndices"], [1])

    saved = value(page, "session.export")
    envelope = json.loads(saved)
    compare("session version for v2", envelope["sessionVersion"], 3)
    volume, = [source["volume"] for source in envelope["sources"]]
    canonical = "document => JSON.stringify(document)"
    compare("original results document", page.evaluate(canonical, volume["results"]), page.evaluate(canonical, document))
    compare("derived records omitted", sorted(set(volume) & {"molden", "resultsDisplay", "report"}), [])
    value(page, "session.import", text=saved)
    compare("v2 session restores the identical Results report and readbacks", value(page, "results.describe"), first)
    compare("v2 session restores the same list and availability", value(page, "orbitals.list")["orbitals"], orbitals)


@pytest.mark.parametrize(("case", "code", "switch"), [
    ("combined-containment-broken-energy-reference", "missing-energy-reference", True),
    ("combined-containment-malformed-gradient", "invalid-shape", False),
    ("combined-containment-negated-gradient", "gradient-probe-mismatch", False),
])
def test_v2_contained_gradient(page, app_url, case, code, switch):
    from tools.fixtures.make_results_v2_browser_reports import case_document

    path = V2_FIXTURES / "cases" / f"{case}.json"
    document = case_document(json.loads(path.read_text()), V2_FIXTURES)
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    _, result = open_v2_document(page, case, document)
    compare("contained gradient diagnostic", [row["code"] for row in result["report"]["diagnostics"]], [code])
    compare("surviving transitions", len(result["transitions"]), 3)
    state = next(row for row in result["states"] if row["index"] == 1)
    panel = open_results(page)
    row = panel.get_by_role("row").filter(has=page.get_by_role("rowheader", name=state["label"], exact=True))
    compare("the marked state is still displayed", row.count(), 1)
    compare("contained gradient toggle", row.get_by_role("checkbox", name=f"{state['label']} forces").count(), int(switch))
    if switch:
        compare("gradient energy qualifier is omitted", "gradientOf" in state, False)
        compare("gradient verification reason", state["marks"]["gradient"]["reason"], "missing-input")
        compare("gradient energy target is unknown in the panel",
                row.get_by_text("energy target unknown", exact=False).count(), 1)
    else:
        compare("field rejection mark", state["marks"]["gradient"], {"status": "rejected", "code": code})
        compare("rejected gradient omitted", "gradient" in state, False)
        refused = command(page, "results.show", quantity="forces", state=1)
        compare("rejected forces cannot be shown", refused["error"]["code"], "not-available")
        compare("refusal names the diagnostic", refused["error"]["details"]["details"]["actual"], code)


@pytest.mark.parametrize(("name", "code"), [
    ("certificate-mismatch", "certificate-mismatch"),
    ("high-l", "unsupported-angular-momentum"),
    ("forte2-hf-spinor-ci", "two-component-not-rendered"),
])
def test_v2_unavailable_surfaces_stay_listed(page, app_url, name, code):
    from tools.fixtures.make_results_v2_browser_reports import case_document

    path = V2_FIXTURES / "cases" / f"{name}.json"
    document = case_document(json.loads(path.read_text()), V2_FIXTURES) if path.is_file() else None
    if code == "certificate-mismatch":
        # The corpus case has one set. Add an independent set with no probe
        # record to test that rejection stays local to the certified set.
        original, = document["orbitals"]["sets"]
        document["orbitals"]["sets"].append({**original, "id": "control"})
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    _, result = open_v2_document(page, name, document)
    rows = value(page, "orbitals.list")["orbitals"]
    compare("unavailable orbitals retained", len(rows) == result["orbitalCount"] and bool(rows), True)
    unavailable = [row for row in rows if not row["surface"]["available"]]
    assert unavailable
    compare("unavailable surface code", {row["surface"]["code"] for row in unavailable} == {code}, True)
    if code == "certificate-mismatch":
        compare("only one set is rejected", len({row["set"] for row in unavailable}), 1)
        compare("another set remains renderable", any(row["surface"]["available"] for row in rows), True)
    receipt = command(page, "orbitals.show", indices=[unavailable[0]["index"]])
    compare("unavailable surface fault code", receipt["error"]["code"], "not-available")
    compare("surface fault retains reader diagnostic", receipt["error"]["details"]["details"]["actual"], code)
    if code == "two-component-not-rendered":
        transition = next(item for item in result["transitions"] if item.get("dipoleImag"))
        compare_number("complex transition magnitude", transition["dipoleMagnitude"],
                       hypot(*transition["dipole"], *transition["dipoleImag"]))
        panel = open_results(page)
        states = {row["index"]: row["label"] for row in result["states"]}
        label = f"{states[transition['from']]} → {states[transition['to']]} transition dipole"
        compare("complex transition control disabled", panel.get_by_role("checkbox", name=label, exact=True).is_disabled(), True)



def test_v2_skips_analysis_and_rejects_ghost_before_replacing_workspace(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    _, describable = open_v2_document(page, "analysis")
    compare("analysis is skipped", any(row["code"] == "unsupported-block" for row in describable["report"]["skipped"]), True)
    compare("analysis document's core orbitals still load", describable["orbitalCount"] > 0, True)
    ghost = V2_FIXTURES / "documents" / "ghost.vibemol.json"
    refusal = command(page, "files.load", files=[{"name": ghost.name, "text": ghost.read_text()}])
    compare("fatal ghost load reports feature code", refusal["error"]["code"], "unsupported-feature")
    compare("rejected file leaves the existing workspace", value(page, "results.describe"), describable)


def test_v2_natural_occupations_show_the_state_spectrum(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    document, description = open_v2_document(page, "forte2-h2-analysis")
    spectrum, = document["orbitals"]["spectra"]
    compare("full-precision state spectrum", description["spectra"], [{**spectrum, "marks": {}}])
    panel = open_results(page)
    table = panel.get_by_role("table", name="Natural occupations")
    row = table.locator("tbody tr")
    compare("spectrum table heading and placement", table.is_visible(), True)
    compare("state label matches the States table",
            row.get_by_role("rowheader").inner_text(),
            panel.get_by_role("table", name="States").locator("tbody tr").get_by_role("rowheader").inner_text())
    values = spectrum["occupations"]
    compare("state spectrum cells", row.get_by_role("cell").all_inner_texts(),
            [spectrum["space"], spectrum["stage"], "—", "10", ", ".join(f"{item:.4f}" for item in values), ""])
    full_precision = row.get_by_role("cell").nth(4).get_attribute("title")
    compare("spectrum hover precision", [float(item) for item in full_precision.split(", ")], values)
    compare("spectrum contains no orbital links or controls", table.locator("a, button").count(), 0)
    compare("caption identifies eigenvalues of the active density block",
            panel.get_by_text("Eigenvalues of the active density block", exact=False).is_visible(), True)


def test_v2_analysis_session_preserves_spectra_and_skips_other_blocks(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    document, description = open_v2_document(page, "analysis")
    compare("still skipped analysis blocks", description["report"]["skipped"], [
        {"path": "$.orbitals.embeddings", "code": "unsupported-block"},
    ])
    spectrum, = document["orbitals"]["spectra"]
    compare("full-precision ensemble spectrum", description["spectra"], [{**spectrum, "marks": {}}])
    panel = open_results(page)
    captions = panel.locator("table caption").all_inner_texts()
    compare("spectrum follows transitions", captions[captions.index("Transitions") + 1], "Natural occupations")
    table = panel.get_by_role("table", name="Natural occupations")
    compare("ensemble row label", table.get_by_role("rowheader").inner_text(), "ensemble " + spectrum["density"]["ensemble"])

    saved = value(page, "session.export")
    value(page, "session.import", text=saved)
    compare("analysis report and spectrum survive a session round trip", value(page, "results.describe"), description)


def test_version_3_session_saved_by_0_10_25_displays_its_spectrum(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    path = Path(__file__).parent / "data" / "results-v2-analysis-0.10.25.session.json"
    saved = path.read_text()
    original = json.loads(saved)
    compare("historical session identity", [original["appVersion"], original["sessionVersion"]], ["0.10.25", 3])
    document, description = open_v2_document(page, "analysis")
    compare("historical session stores the original analysis document", original["sources"][0]["volume"]["results"], document)

    value(page, "session.import", text=saved)
    compare("historical session revalidates with the Browser profile", value(page, "results.describe"), description)
    table = open_results(page).get_by_role("table", name="Natural occupations")
    compare("historical session shows its ensemble spectrum",
            table.get_by_role("rowheader").inner_text(), "ensemble ensemble")


def configurations_case(name):
    from tools.fixtures.make_results_v2_browser_reports import case_document

    path = V2_FIXTURES / "cases" / f"{name}.json"
    return case_document(json.loads(path.read_text()), V2_FIXTURES)


def test_v2_h2_leading_configurations_and_orbital_controls(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    doc, description = open_v2_document(page, "forte2-h2-analysis")
    config = doc["states"][0]["configurations"]
    orbitals = value(page, "orbitals.list")["orbitals"]
    by_row = {(row["set"], row["row"]): row["index"] for row in orbitals}
    indices = [by_row[(config["set"], row)] for row in config["rows"]]
    compare("configuration API indices agree with orbitals.list", description["states"][0]["configurations"],
            {**config, "orbitalIndices": indices, "marks": {}})
    value(page, "orbitals.show", indices=[indices[1]])
    panel = open_results(page)
    panel.get_by_text("Leading configurations", exact=True).click()
    table = panel.get_by_role("table", name="Leading configurations", exact=True)
    rows = table.locator("tbody tr")
    first = rows.first.get_by_role("cell").all_inner_texts()
    compare("H2 displays its five leading entries", rows.count(), 5)
    compare("first determinant and formatted weight", ["".join(first[:len(indices)]), first[len(indices)]],
            ["2000000000", f"{config['entries'][0]['weight']:.4f}"])
    compare("represented weight and truncation", panel.get_by_text(
        f"Represented weight {config['representedWeight']:.4f} · top 5 by weight", exact=True).is_visible(), True)
    for column, name in enumerate(["weight", "coefficient"], len(indices)):
        cell = rows.first.get_by_role("cell").nth(column)
        compare(f"rounded and exact {name}", [cell.inner_text(), exact(cell)],
                [f"{config['entries'][0][name]:.4f}", config["entries"][0][name]])
    compare("restricted determinant legend", panel.get_by_text(
        "2 doubly occupied · a alpha · b beta · 0 empty", exact=True).is_visible(), True)
    buttons = table.get_by_role("button")
    compare("orbitals are numbered in configuration order", buttons.all_inner_texts(), [str(i) for i in indices])
    compare("coefficient hover explains its sign", table.get_by_role(
        "columnheader", name="Coefficient (informational)").get_attribute("title"),
        "The sign depends on the producer’s ordering of creation operators.")
    buttons.first.click()
    read_visible = """async () => {
        const snapshot = JSON.parse((await VibeMolCommands.run('session.export', {})).value);
        return snapshot.graph.scenes.flatMap(scene => scene.layers).filter(
          layer => layer.visible && Number.isInteger(layer.moldenMoIndex)
        ).map(layer => layer.moldenMoIndex + 1);
    }"""
    page.wait_for_function("(expected) => (" + read_visible + ")().then(indices => "
                           "indices.length === 1 && indices[0] === expected)", arg=indices[0])
    compare("configuration orbital opens exclusively", page.evaluate(read_visible), indices[:1])


@pytest.mark.parametrize(("name", "legend", "occupation", "available"), [
    ("configurations-unrestricted", "Partner set beta · 2 doubly occupied · a alpha · b beta · 0 empty", "ba", True),
    ("configurations-spinor", "1 occupied · 0 empty", "111111110000", False),
])
def test_v2_configuration_spin_legends(page, app_url, name, legend, occupation, available):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    doc, description = open_v2_document(page, name, configurations_case(name))
    config = description["states"][0]["configurations"]
    orb = next(orbital for orbital in value(page, "orbitals.list")["orbitals"] if orbital["index"] == config["orbitalIndices"][0])
    compare("configuration uses the stored set", config["set"], doc["states"][0]["configurations"]["set"])
    panel = open_results(page)
    panel.get_by_text("Leading configurations", exact=True).click()
    compare("spin-specific determinant legend", panel.get_by_text(legend, exact=True).is_visible(), True)
    table = panel.get_by_role("table", name="Leading configurations", exact=True)
    compare("occupation order", "".join(table.locator("tbody code").all_inner_texts()), occupation)
    button = table.get_by_role("button").first
    compare("configuration orbital availability", button.is_enabled(), available)
    if not available:
        compare("disabled control names the orbital list fault", button.get_attribute("title"),
                f"Orbital surface unavailable ({orb['surface']['code']}).")


def test_v2_invalid_configurations_keep_the_state_in_the_panel(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    name = "invalid-configurations"
    doc, description = open_v2_document(page, name, configurations_case(name))
    compare("invalid configurations omitted", "configurations" in description["states"][0], False)
    panel = open_results(page)
    compare("state remains in the panel", panel.get_by_role(
        "rowheader", name=doc["states"][0]["label"], exact=True).is_visible(), True)
    compare("rejected configuration disclosure omitted", panel.get_by_text("Leading configurations", exact=True).count(), 0)


def test_v2_water_properties_match_document_frame(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    document, description = open_v2_document(page, "forte2-water-analysis")
    panel = open_results(page)
    section = panel.get_by_role("region", name="Properties", exact=True)
    atoms = section.get_by_role("table", name="Atom properties", exact=True)
    mulliken, iao, quadrupole = document["properties"]["entries"]
    compare("center index and element in structure order", atoms.locator("tbody th").all_inner_texts(),
            ["0 · O", "1 · H", "2 · H"])
    charges = [[exact(cell) for cell in row.get_by_role("cell").all()]
               for row in atoms.locator("tbody tr").all()]
    compare("stored Mulliken and IAO charges", charges, list(map(list, zip(mulliken["values"], iao["values"]))))
    compare("both charge sums verified",
            [row["status"] for row in description["report"]["checks"] if row["check"] == "charge-sum"],
            ["verified", "verified"])
    compare("charges are shown to four decimals", atoms.locator("tbody td").first.inner_text(), f"{mulliken['values'][0]:.4f}")
    tensor = section.get_by_role("table", name="State properties", exact=True)
    grid = tensor.locator(".resultsPropertyGrid span")
    stored = [value for row in quadrupole["values"] for value in row]
    compare("quadrupole grid", [exact(cell) for cell in grid.all()], stored)
    compare("rounding shows no negative zero", grid.all_inner_texts(), [f"{value:.4f}".replace("-0.0000", "0.0000") for value in stored])
    volume = json.loads(value(page, "structure.export"))["volume"]
    compare("coordinates agree with the quadrupole's document frame",
            [volume["units"], [[atom[axis] for axis in "xyz"] for atom in volume["atoms"]]],
            ["bohr", document["structure"]["coordinates"]])


def test_v2_correlation_pairs_open_exact_set_rows(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    document, description = open_v2_document(page, "forte2-h2-analysis")
    entries = description["properties"]
    compare("both totals as stored", [entry["values"] for entry in entries if entry["property"] == "correlation.total"],
            [entry["values"] for entry in document["properties"]["entries"] if entry["property"] == "correlation.total"])
    for entry in entries:
        if entry["property"] == "correlation.total":
            compare_number("published H₂ correlation total", entry["values"], 0.512615148, relative=1e-9)
    orbitals = value(page, "orbitals.list")["orbitals"]
    by_row = {(row["set"], row["row"]): row["index"] for row in orbitals}
    value(page, "orbitals.show", indices=[by_row["active-space", 0]])
    panel = open_results(page)
    for set_id, rounded in [("active-space", 0.416025017), ("max-correlated-0", 0.511668631)]:
        table = panel.locator("table", has=page.locator(
            "caption", has_text=f"correlation.pair · {document['states'][0]['label']} · ci · cumulant-norm-v1 · {set_id}"))
        entry = next(item for item in entries if item["property"] == "correlation.pair" and item["set"] == set_id)
        expected = [by_row[set_id, row] for row in entry["rows"]]
        compare("pair indices match orbitals.list", entry["orbitalIndices"], expected)
        compare_number("published H₂ pair element", entry["values"][0][1], rounded, relative=1e-9)
        first_row = table.locator("tbody tr").first
        compare("pair diagonal is blank", first_row.get_by_role("cell").first.inner_text(), "")
        cell = first_row.get_by_role("cell").nth(1).get_by_role("button")
        label = f"Orbital {expected[0]} in {set_id} × Orbital {expected[1]} in {set_id}: {entry['values'][0][1]}"
        compare("cell accessible label and full-precision tooltip",
                [cell.get_attribute("aria-label"), cell.get_attribute("data-tooltip")], [label, label])
        compare("pair element is shown to four decimals", cell.inner_text(), f"{entry['values'][0][1]:.4f}")
        if set_id == "max-correlated-0":
            cell.click()
            visible = """async () => {
                const result = JSON.parse((await VibeMolCommands.run('session.export', {})).value);
                return result.graph.scenes.flatMap(scene => scene.layers)
                    .filter(layer => layer.visible && Number.isInteger(layer.moldenMoIndex))
                    .map(layer => layer.moldenMoIndex + 1).sort((a, b) => a - b);
            }"""
            page.wait_for_function("(expected) => (" + visible + ")().then("
                                   "indices => JSON.stringify(indices) === JSON.stringify(expected))",
                                   arg=sorted(expected[:2]))
            compare("pair opens exactly the two rotated surfaces", page.evaluate(visible), sorted(expected[:2]))


@pytest.mark.parametrize(("case", "code"), [
    ("unknown-property", "unknown-property"),
    ("unknown-correlation-property", "unknown-property"),
    ("unknown-correlation-values", "unknown-property"),
    ("charge-sum-mismatch", "charge-sum-mismatch"),
])
def test_v2_properties_display_warns_without_showing_unknown_values(page, app_url, case, code):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    doc, description = open_v2_document(page, case, configurations_case(case))
    panel = open_results(page)
    section = panel.get_by_role("region", name="Properties", exact=True)
    if case in ("unknown-property", "charge-sum-mismatch"):
        custom = section.locator("caption", has_text="x-pair · custom")
        compare("custom pair uses its definition", custom.is_visible(), True)
        legend = custom.locator("..").locator("..").locator("p").last
        compare("custom property tooltip contains unit and convention", legend.get_attribute("data-tooltip"),
                "1 · Model weights")
    if case == "charge-sum-mismatch":
        charges = section.get_by_role("table", name="Atom properties", exact=True)
        header = charges.get_by_role("columnheader", name="charges.mulliken", exact=False)
        compare("charge-sum warning marks the column", header.inner_text().endswith(" · inconsistent"), True)
        compare("marked charge is still shown", exact(charges.locator("tbody td").first),
                doc["properties"]["entries"][0]["values"][0])
    else:
        unknown = doc["properties"]["entries"][-1]["property"]
        compare("unknown property excluded from API",
                any(row["property"] == unknown for row in description["properties"]), False)
        compare("unknown property omitted from tables", section.get_by_text(unknown, exact=False).count(), 0)
    panel.locator("summary").first.click()
    compare("diagnostic remains visible", panel.locator("li", has_text=f"warning · {code} ·").is_visible(), True)


def test_v2_small_values_keep_their_digits(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    document = json.loads((V2_FIXTURES / "documents" / "forte2-water-analysis.vibemol.json").read_text())
    quadrupole = document["properties"]["entries"][2]
    for size, expected in ((3e-6, "0.000003"), (3.2164e-6, "3.216e-6"), (0.0032164, "0.003216"), (1234.56789, "1234.5679")):
        quadrupole["values"] = [[size, 0, 0], [0, -size, 0], [0, 0, 0]]
        open_v2_document(page, "small", document)
        panel = page.locator("#resultsPanel")
        if not panel.is_visible():
            open_results(page)
        grid = panel.locator(".resultsPropertyGrid span")
        compare(f"{size} is readable", [float(grid.first.inner_text()), exact(grid.first)], [float(expected), size])
        compare(f"zeros beside {size}", float(grid.nth(1).inner_text()), 0.0)


def test_v2_property_pairs_disable_unavailable_surfaces(page, app_url):
    page.goto(app_url + "?appearanceStudy=1", wait_until="commit")
    page.wait_for_function("() => window.VibeMolCommands && document.querySelector('#canvas')")
    document = json.loads((V2_FIXTURES / "documents" / "forte2-h2-analysis.vibemol.json").read_text())
    document["checks"]["probes"]["values"][0][0] += 1
    _, description = open_v2_document(page, "h2-unavailable-pair", document)
    property_entry = next(row for row in description["properties"]
                          if row["property"] == "correlation.pair" and row["set"] == "active-space")
    indices = property_entry["orbitalIndices"][:2]
    orbitals = {row["index"]: row for row in value(page, "orbitals.list")["orbitals"]}
    compare("orbital list identifies the unavailable set", [orbitals[index]["surface"]["code"] for index in indices],
            ["certificate-mismatch", "certificate-mismatch"])
    panel = open_results(page)
    control = panel.get_by_role("button", name=f"Orbital {indices[0]} in active-space × Orbital {indices[1]} in active-space:",
                                exact=False)
    compare("pair button is disabled", control.is_disabled(), True)
    compare("disabled pair exposes the underlying code", "(certificate-mismatch)" in control.get_attribute("title"), True)
