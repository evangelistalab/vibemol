import json
from pathlib import Path
import re
from types import SimpleNamespace

from IPython.display import Image
import numpy as np
import pytest

from api.vibemol_client import vibemol
from vibemol import CommandError, CommandFuture, PendingResult, Viewer, __version__
from vibemol.results import ResultsError


@pytest.fixture
def viewer(monkeypatch):
    model = Viewer()
    sent = []
    monkeypatch.setattr(model, "send", sent.append)
    yield model, sent
    model.close()


def deliver(model, **message):
    model._handle_custom_msg(message, [])


def test_tokens_and_default_traits():
    first, second = Viewer(), Viewer()
    try:
        assert re.fullmatch(r"[A-Za-z0-9_-]{32,}", first.token)
        assert first.token != second.token
        assert first.height == 640
        assert first.url == "https://vibemol.org/"
        assert first.ready is False
        assert first.app_info == {}
        assert first.selection is first.calculations is first.last_error is None
    finally:
        first.close()
        second.close()


def test_local_url_and_explicit_override():
    local = Viewer(source="local", local_port=8765, height=350)
    explicit = Viewer(url="https://example.org/viewer/?theme=dark", source="unused", local_port=0)
    try:
        assert (local.url, local.height) == ("http://localhost:8765/", 350)
        assert explicit.url == "https://example.org/viewer/?theme=dark"
    finally:
        local.close()
        explicit.close()


@pytest.mark.parametrize("url", ["file:///tmp/index.html", "javascript:alert(1)", "/viewer", "https://", "https://host.test:bad"])
def test_non_http_or_invalid_urls_are_rejected(url):
    with pytest.raises(ValueError):
        Viewer(url=url)


def test_load_matches_the_html_embed_normalizer(viewer, tmp_path):
    model, sent = viewer
    water = tmp_path / "water.xyz"
    water.write_text("1\nwater\nO 0 0 0\n")
    files = [water, {"name": "encoded.xyz", "base64": "YWJj"}, ("memory.xyz", b"hydrated"),
             {"name": "custom.xyz", "path": water}, {"name": "text.xyz", "text": "inline"}]
    old = vibemol(files, options={"newScenes": True}, clear_first=False, auto_display=False).data
    legacy_payload = json.loads(re.search(r"const payload = (.+);", old)[1])
    future = model.load(files, newScenes=True, clear_first=False)
    assert not future.done()
    assert sent[-1]["command"] == "files.load"
    assert sent[-1]["params"] == {key: legacy_payload[key] for key in ("files", "options")}
    deliver(model, kind="response", id=sent[-1]["id"], result={"ok": True})
    model.load(str(water), str(water), clearFirst=False)
    assert len(sent[-1]["params"]["files"]) == 2
    assert sent[-1]["params"]["options"] == {"clearFirst": False}
    with pytest.raises(ValueError):
        model.load()


def test_load_results_validates_before_sending_and_uses_the_title(viewer):
    model, sent = viewer
    with pytest.raises(ResultsError):
        model.load_results({"title": "invalid"})
    assert sent == []
    path = Path(__file__).resolve().parents[2] / "tests" / "fixtures" / "results" / "valid" / "complete.json"
    document = json.loads(path.read_text())
    future = model.load_results(document, clear_first=False)
    request, = sent
    assert request["command"] == "files.load"
    assert request["params"]["options"] == {"clearFirst": False}
    record, = request["params"]["files"]
    assert record["name"] == f"{document['title']}.vibemol.json"
    assert json.loads(record["text"]) == document
    assert not future.done()


def test_requests_resolve_by_id_and_notify_callbacks(viewer):
    model, sent = viewer
    first = model.run("app.info")
    second = model.run("edit.getSelection")
    first_request, = sent
    first_id = first_request["id"]
    assert first_request == {"kind": "request", "id": first_id, "command": "app.info", "params": {}}
    assert not first.done()
    with pytest.raises(PendingResult, match="later cell"):
        first.result()
    observed = []
    second.add_done_callback(lambda future: observed.append((future, future.result())))
    deliver(model, kind="response", id="unknown", result={"ok": True, "value": 42})
    assert sent == [first_request]
    assert not first.done() and not second.done()
    failure = {"code": "rejected", "message": "No active system", "details": {"code": "NO_SYSTEM"}}
    deliver(model, kind="response", id=first_id, result={"ok": False, "error": failure})
    assert [request["command"] for request in sent] == ["app.info", "edit.getSelection"]
    second_id = sent[-1]["id"]
    assert first_id != second_id
    assert not second.done() and observed == []
    deliver(model, kind="response", id=second_id, result={"ok": True, "value": {"indices": [2]}})
    assert observed == [(second, {"indices": [2]})]
    assert second.done()
    second.add_done_callback(lambda future: observed.append("late"))
    assert observed[-1] == "late"
    with pytest.raises(CommandError) as error:
        first.result()
    assert (error.value.code, error.value.message, error.value.details) == tuple(failure.values())
    deliver(model, kind="response", id=first_id, result={"ok": True, "value": 42})
    with pytest.raises(CommandError):
        first.result()


def test_two_commands_send_one_at_a_time(viewer):
    model, sent = viewer
    first = model.run("app.info")
    second = model.run("edit.getSelection")
    assert [request["command"] for request in sent] == ["app.info"]
    deliver(model, kind="response", id=sent[0]["id"], result={"ok": True, "value": 1})
    assert first.result() == 1
    assert not second.done()
    assert [request["command"] for request in sent] == ["app.info", "edit.getSelection"]
    deliver(model, kind="response", id=sent[1]["id"], result={"ok": True, "value": 2})
    assert second.result() == 2


@pytest.mark.parametrize("error_type", [TypeError, ValueError])
def test_send_exception_fails_one_future_and_advances_the_queue(viewer, monkeypatch, error_type):
    model, sent = viewer

    def send(request):
        sent.append(request)
        if request["command"] == "invalid":
            raise error_type("cannot send the request")

    monkeypatch.setattr(model, "send", send)
    first = model.run("app.info")
    invalid = model.run("invalid")
    following = model.run("edit.getSelection")
    assert len(sent) == 1
    deliver(model, kind="response", id=sent[0]["id"], result={"ok": True})
    assert first.done()
    assert [request["command"] for request in sent] == ["app.info", "invalid", "edit.getSelection"]
    with pytest.raises(CommandError, match="cannot send the request") as error:
        invalid.result()
    assert error.value.code == "failed"
    deliver(model, kind="response", id=sent[-1]["id"], result={"ok": True, "value": 42})
    assert following.result() == 42


def test_commands_from_done_callbacks_join_the_end_of_the_queue(viewer):
    model, sent = viewer
    first = model.run("app.info")
    second = model.run("edit.getSelection")
    callback_futures = []
    first.add_done_callback(lambda _: callback_futures.append(model.orbitals()))

    deliver(model, kind="response", id=sent[0]["id"], result={"ok": True})
    assert [request["command"] for request in sent] == ["app.info", "edit.getSelection"]
    third, = callback_futures
    assert not second.done() and not third.done()
    deliver(model, kind="response", id=sent[1]["id"], result={"ok": True})
    assert [request["command"] for request in sent] == ["app.info", "edit.getSelection", "orbitals.list"]
    assert second.done() and not third.done()
    deliver(model, kind="response", id=sent[2]["id"], result={"ok": True, "value": []})
    assert third.result() == []


def test_mode_and_orbital_methods_forward_futures_and_preserve_refusal(viewer):
    model, sent = viewer
    mode = model.set_mode("edit")
    assert not mode.done()
    assert sent[-1]["command"] == "view.setMode"
    assert sent[-1]["params"] == {"mode": "edit"}
    applied = {"mode": "edit", "surfacesSuppressed": True}
    deliver(model, kind="response", id=sent[-1]["id"], result={"ok": True, "value": applied})
    assert mode.result() == applied

    show = model.show_orbitals([10, 11], exclusive=False)
    assert not show.done()
    assert [request["command"] for request in sent] == ["view.setMode", "orbitals.show"]
    assert sent[-1]["params"] == {"indices": [10, 11], "exclusive": False}
    refusal = {"code": "not-available",
               "message": "Orbital surfaces are hidden in Edit mode; call view.setMode('view') first.",
               "details": applied}
    deliver(model, kind="response", id=sent[-1]["id"], result={"ok": False, "error": refusal})
    with pytest.raises(CommandError) as error:
        show.result()
    assert error.value.code == refusal["code"]
    assert str(error.value) == error.value.message == refusal["message"]
    assert error.value.details == refusal["details"]
    assert len(sent) == 2


def test_startup_requests_are_replayed_in_order_after_frontend_attachment(viewer):
    model, sent = viewer
    first = model.run("app.info")
    startup = sent.copy()
    second = model.run("edit.getSelection")
    third = model.orbitals()
    assert sent == startup
    deliver(model, kind="frontend-attached")
    assert sent == startup + [{"kind": "frontend-sync"}] + startup
    deliver(model, kind="frontend-attached")
    assert sent[-1] == {"kind": "frontend-sync"}
    assert not first.done() and not second.done()
    deliver(model, kind="response", id=startup[0]["id"], result={"ok": True})
    second_request = sent[-1]
    assert second_request["command"] == "edit.getSelection"
    deliver(model, kind="frontend-attached")
    assert sent[-1] == {"kind": "frontend-sync"}
    deliver(model, kind="response", id=second_request["id"], result={"ok": True})
    third_request = sent[-1]
    assert third_request["command"] == "orbitals.list"
    deliver(model, kind="response", id=third_request["id"], result={"ok": True})
    assert [request["id"] for request in sent if request["kind"] == "request"] == [
        startup[0]["id"], startup[0]["id"], second_request["id"], third_request["id"],
    ]
    assert first.done() and second.done() and third.done()


def test_incompatible_ready_fails_pending_and_future_requests(viewer):
    model, sent = viewer
    pending = model.run("app.info")
    queued = model.run("edit.getSelection")
    from_callback = []
    pending.add_done_callback(lambda _: from_callback.append(model.orbitals()))
    deliver(model, kind="ready", info={"appVersion": "other", "commandVersion": 2})
    assert model.ready is False
    assert model.app_info["commandVersion"] == 2
    assert model.last_error["code"] == "incompatible"
    nested, = from_callback
    for future in (pending, queued, nested, model.run("edit.getSelection")):
        assert future.done()
        with pytest.raises(CommandError) as error:
            future.result()
        assert error.value.code == "incompatible"
    assert len(sent) == 1
    deliver(model, kind="ready", info={"appVersion": "current", "commandVersion": 1})
    assert model.ready is True
    assert model.last_error is None


def test_sequential_commands_capability():
    assert Viewer.sequential_commands is True


def test_widget_version_matches_project_metadata():
    pyproject = Path(__file__).resolve().parents[1] / "pyproject.toml"
    project = pyproject.read_text().split("[project]", 1)[1].split("\n[", 1)[0]
    version = re.search(r'^version\s*=\s*"([^"]+)"$', project, re.MULTILINE)
    assert version is not None
    assert __version__ == version[1] == "0.12.2"


C1 = {"kind": "labels", "labels": ["C1"]}
SITES = {"system": {"systemId": "s1", "fingerprint": "s1:1"}, "anchor": C1, "element": "O", "bondOrder": 1}
PLACE_C = {"operation": "placeAtom", "system": {"new": True}, "element": "C",
           "position": [0, 0, 0], "hydrogens": "adjust", "warnings": "reject"}


def test_load_forwards_xyz_units_and_returns_receipt(viewer):
    model, sent = viewer
    future = model.load(("single.xyz", "1\nSingle\nC 1 2 3\n"), units="angstrom")
    assert isinstance(future, CommandFuture)
    assert sent[0]["command"] == "files.load"
    assert sent[0]["params"]["options"] == {"clearFirst": True, "units": "angstrom"}
    receipt = {"ok": True, "loadedCount": 1, "loadedNames": ["single.xyz"],
               "xyzUnits": [{"name": "single.xyz", "units": "angstrom", "converted": False, "prompted": False}]}
    deliver(model, kind="response", id=sent[0]["id"], result={"ok": True, "value": receipt})
    assert future.result() == receipt


@pytest.mark.parametrize(("method", "args", "kwargs", "command", "expected"), [
    ("build_catalog", (), {}, "build.catalog", {}),
    ("build_sites", (), SITES, "build.sites", SITES),
    ("validate_build", (), PLACE_C, "build.validate", PLACE_C),
    ("apply_build", (), PLACE_C, "build.apply", PLACE_C),
    ("translate", (C1, (1, 0, 0)), {}, "edit.translate", {"selector": C1, "delta": [1, 0, 0]}),
    ("copy_selection", (C1,), {}, "edit.copySelection", {"selector": C1}),
    ("measurements", (), {}, "measure.list", {}),
    ("measure_value", (("a", "b"),), {}, "measure.value", {"atomIds": ["a", "b"]}),
    ("add_measurement", (["a", "b", "c"],), {}, "measure.add", {"atomIds": ["a", "b", "c"]}),
    ("remove_measurement", ("d",), {}, "measure.remove", {"id": "d"}),
    ("clear_measurements", (), {}, "measure.clear", {}),
    ("configure_measurements", (), {"units": "bohr", "decimals": 0}, "measure.configure",
     {"units": "bohr", "decimals": 0}),
    ("surfaces", (), {}, "surfaces.list", {}),
    ("configure_surface", ("cube-1",), {"visible": False, "auto_iso": False, "pos_color": "#aabbcc"},
     "surfaces.configure", {"id": "cube-1", "visible": False, "autoIso": False, "posColor": "#aabbcc"}),
    ("configure_surface", ("cube-1",), {"enclosed_percent": 97.5}, "surfaces.configure",
     {"id": "cube-1", "enclosedPercent": 97.5}),
    ("configure_surface", ("cube-1",), {"enclosed_percent": None}, "surfaces.configure",
     {"id": "cube-1", "enclosedPercent": None}),
    ("scenes", (), {}, "scene.list", {}),
    ("scene_look", ("s1",), {}, "scene.look", {"key": "s1"}),
    ("set_scene_look", ("s1",), {"colors": None}, "scene.setLook", {"key": "s1", "colors": None}),
    ("set_scene_look", ("s1",), {"element_colors": [{"element": 6, "color": None}]},
     "scene.setLook", {"key": "s1", "elementColors": [{"element": 6, "color": None}]}),
    ("set_scene_visible", ("s1", False), {}, "scene.setVisible", {"key": "s1", "visible": False}),
    ("activate_scene", ("s1",), {}, "scene.activate", {"key": "s1", "solo": False}),
    ("activate_scene", ("s1",), {"solo": True}, "scene.activate", {"key": "s1", "solo": True}),
    ("set_pose", (), {"position": (1, 2, 3), "zoom": 2}, "view.pose",
     {"position": [1, 2, 3], "zoom": 2, "reset": False}),
    ("set_pose", (), {"reset": True, "orbit": {"azimuth": 90, "elevation": 5}}, "view.pose",
     {"reset": True, "orbit": {"azimuth": 90, "elevation": 5}}),
    ("looks", (), {}, "looks.list", {}),
    ("apply_look", (), {"style": "basic"}, "looks.apply", {"style": "basic"}),
    ("figure_targets", (), {}, "figure.targets", {}),
    ("load_example", ("sample-cube",), {}, "files.importExample", {"id": "sample-cube", "clearFirst": True}),
    ("load_pubchem", ("benzene",), {}, "files.importPubChem", {"query": "benzene", "clearFirst": False}),
    ("load_pubchem", (), {"cid": 241, "clear_first": True}, "files.importPubChem", {"cid": 241, "clearFirst": True}),
    ("clear", (), {}, "session.clear", {}),
    ("configure_grid", (), {"spacing": 0.3}, "orbitals.configureGrid", {"spacing": 0.3}),
    ("reset_vibration", (), {}, "vibrations.reset", {}),
    ("orbitals", (), {}, "orbitals.list", {}),
    ("describe_results", (), {}, "results.describe", {}),
    ("show_result", ("forces",), {"state": 0}, "results.show", {"quantity": "forces", "state": 0}),
    ("show_result", ("transitionDipole",), {"transition": (0, 1)}, "results.show",
     {"quantity": "transitionDipole", "from": 0, "to": 1}),
    ("hide_result", ("dipole",), {"state": 0}, "results.hide", {"quantity": "dipole", "state": 0}),
    ("hide_result", ("transitionDipole",), {"transition": (0, 1)}, "results.hide",
     {"quantity": "transitionDipole", "from": 0, "to": 1}),
    ("list_vibrations", (), {}, "vibrations.list", {}),
    ("set_vibration", (), {"mode": 0, "amplitude": 0, "playing": False, "arrows": False}, "vibrations.set",
     {"mode": 0, "amplitude": 0, "playing": False, "arrows": False}),
    ("show_orbitals", ((10, 11),), {}, "orbitals.show", {"indices": [10, 11], "exclusive": True}),
    ("hide_orbitals", (), {}, "orbitals.hide", {}),
    ("hide_orbitals", ((11,),), {}, "orbitals.hide", {"indices": [11]}),
    ("configure_orbitals", (), {"indices": (10,), "iso": 0.04, "opacity": 0},
     "orbitals.configure", {"indices": [10], "iso": 0.04, "opacity": 0}),
    ("configure_orbitals", ((10,),), {"enclosed_percent": 90}, "orbitals.configure",
     {"indices": [10], "enclosedPercent": 90}),
    ("set_view", (), {}, "view.set", {"fit": True}),
    ("set_view", (), {"axis": "+x", "fit": False, "projection": "orthographic"}, "view.set",
     {"axis": "+x", "fit": False, "projection": "orthographic"}),
    ("set_atom_vectors", ("forces", np.array([[0, 1, 0]]), "#AA0099"),
     {"max_length": 1, "atomic_numbers": np.array([6])}, "vectors.setAtoms",
     {"name": "forces", "values": [[0, 1, 0]], "color": "#AA0099", "maxLength": 1, "atomicNumbers": [6]}),
    ("set_atom_vectors", ("forces", [(0, 1, 0)], "#AA0099"), {"scale": 2}, "vectors.setAtoms",
     {"name": "forces", "values": [[0, 1, 0]], "color": "#AA0099", "scale": 2}),
    ("set_arrow", ("dipole", (0, 0, 1), "#AA0099"), {"length": 1}, "vectors.setArrow",
     {"name": "dipole", "vector": [0, 0, 1], "color": "#AA0099", "length": 1, "heads": "tip"}),
    ("set_arrow", ("dipole", (0, 0, 1), "#AA0099"), {"scale": 2, "origin": (0, 0, 0), "heads": "both"},
     "vectors.setArrow",
     {"name": "dipole", "vector": [0, 0, 1], "color": "#AA0099", "scale": 2,
      "heads": "both", "anchor": "point", "origin": [0, 0, 0]}),
    ("remove_vectors", ("forces",), {}, "vectors.remove", {"name": "forces"}),
    ("clear_vectors", (), {}, "vectors.clear", {}),
])
def test_scientific_widget_requests_are_asynchronous(viewer, method, args, kwargs, command, expected):
    model, sent = viewer
    future = getattr(model, method)(*args, **kwargs)
    assert isinstance(future, CommandFuture)
    assert not future.done()
    assert len(sent) == 1
    assert sent[0] == {"kind": "request", "id": sent[0]["id"], "command": command, "params": expected}
    deliver(model, kind="response", id=sent[0]["id"], result={"ok": True, "value": {"name": method}})
    assert future.result() == {"name": method}


@pytest.mark.parametrize("fmt", ["png", "svg"])
def test_figure_display(viewer, fmt):
    from base64 import b64decode, b64encode
    from IPython.display import SVG

    model, sent = viewer
    targets = [{"id": "layer", "label": "π"}]
    future = model.export_figure(targets, width=512, format=fmt)
    assert isinstance(future, CommandFuture) and not future.done()
    assert sent[-1]["command"] == "figure.export"
    assert sent[-1]["params"] == {"targets": targets, "width": 512, "format": fmt}
    mime = "image/png" if fmt == "png" else "image/svg+xml"
    data = b64decode("iVBORw0KGgo=") if fmt == "png" else "<svg><text>π</text></svg>".encode()
    payload = {"mime": mime, "dataBase64": b64encode(data).decode()}
    deliver(model, kind="response", id=sent[-1]["id"], result={"ok": True, "value": payload})
    result = future.result()
    if fmt == "png":
        assert isinstance(result, Image) and result.data == data
    else:
        assert isinstance(result, SVG) and "π" in result.data


def test_snapshot_returns_an_image_and_preserves_release_errors(viewer):
    model, sent = viewer
    future = model.snapshot(width=64, height=48)
    assert isinstance(future, CommandFuture)
    assert not future.done()
    assert sent[-1]["command"] == "view.snapshot"
    assert sent[-1]["params"] == {"width": 64, "height": 48}
    payload = {"mime": "image/png", "width": 64, "height": 48, "dataBase64": "iVBORw0KGgo="}
    deliver(model, kind="response", id=sent[-1]["id"], result={"ok": True, "value": payload})
    image = future.result()
    assert isinstance(image, Image)
    assert image.data == b"\x89PNG\r\n\x1a\n"

    future = model.snapshot()
    assert sent[-1]["params"] == {}
    error = {"code": "failed", "message": "The PNG exceeds the 40 MB response limit."}
    deliver(model, kind="response", id=sent[-1]["id"], result={"ok": False, "error": error})
    with pytest.raises(CommandError) as raised:
        future.result()
    assert raised.value.code == error["code"]
    assert str(raised.value) == error["message"]


@pytest.mark.parametrize("already_finished", [False, True])
@pytest.mark.parametrize("kind", ["value", "snapshot", "failure"])
def test_future_display_shows_decoded_result(viewer, monkeypatch, kind, already_finished):
    model, sent = viewer
    shown, updated = [], []
    handle = SimpleNamespace(update=updated.append)

    def display(content, *, display_id):
        assert display_id is True
        shown.append(content)
        return handle

    monkeypatch.setattr("IPython.display.display", display)
    future = model.snapshot(width=64, height=48) if kind == "snapshot" else model.run("app.info")
    result = {
        "value": {"ok": True, "value": {"commandVersion": 1}},
        "snapshot": {"ok": True, "value": {"mime": "image/png", "dataBase64": "iVBORw0KGgo="}},
        "failure": {"ok": False, "error": {"code": "not-available", "message": "No active structure."}},
    }[kind]

    def finish():
        deliver(model, kind="response", id=sent[0]["id"], result=result)

    if already_finished:
        finish()
    assert future.display() is handle
    if already_finished:
        content, = shown
        assert updated == []
    else:
        assert shown == ["VibeMol command pending…"]
        assert updated == []
        finish()
        content, = updated

    if kind == "snapshot":
        assert isinstance(content, Image)
        assert content.data == b"\x89PNG\r\n\x1a\n"
    elif kind == "failure":
        assert content == "VibeMol not-available: No active structure."
    else:
        assert content == result["value"]


def test_future_display_logs_update_errors_as_callback_errors(viewer, monkeypatch, caplog):
    model, sent = viewer

    def update(_):
        raise RuntimeError("cannot update the display")

    handle = SimpleNamespace(update=update)
    monkeypatch.setattr("IPython.display.display", lambda *_args, **_kwargs: handle)
    future = model.run("app.info")
    assert future.display() is handle
    deliver(model, kind="response", id=sent[0]["id"], result={"ok": True, "value": 1})
    assert future.result() == 1
    assert "VibeMol command callback failed" in caplog.text
    assert "RuntimeError: cannot update the display" in caplog.text



def test_vector_visibility_methods_send_names_and_omit_them_for_all(viewer):
    model, sent = viewer
    shown = model.show_vectors(("forces", "dipole"))
    hidden = model.hide_vectors()
    assert not shown.done()
    assert not hidden.done()
    assert sent[-1]["command"] == "vectors.show"
    assert sent[-1]["params"] == {"names": ["forces", "dipole"]}
    visible = {"sets": [{"name": "forces", "visible": True}]}
    deliver(model, kind="response", id=sent[-1]["id"], result={"ok": True, "value": visible})
    assert shown.result() == visible
    assert sent[-1]["command"] == "vectors.hide"
    assert sent[-1]["params"] == {}
    invisible = {"sets": [{"name": "forces", "visible": False}]}
    deliver(model, kind="response", id=sent[-1]["id"], result={"ok": True, "value": invisible})
    assert hidden.result() == invisible
