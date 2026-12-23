"""An asynchronous notebook view of the VibeMol command registry."""

from __future__ import annotations

from base64 import b64decode
from collections import deque
import logging
from itertools import count
from pathlib import Path
import secrets
from typing import Callable
from urllib.parse import urlsplit

import anywidget
import traitlets

from ._files import normalize_embed_files
from .results import dumps


_UNSET = object()


class PendingResult(RuntimeError):
    """The matching command response has yet to arrive."""


class CommandError(RuntimeError):
    """A command or the widget transport reported an error."""

    def __init__(self, code: str, message: str, details=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.details = details


class CommandFuture:
    """A response handle for a later cell. This class provides no blocking wait."""

    def __init__(self, decode=None):
        self._decode = decode
        self._response = None
        self._callbacks: list[Callable[[CommandFuture], None]] = []

    def done(self) -> bool:
        return self._response is not None

    def result(self):
        """Read the response in a later cell or a done callback."""
        if not self.done():
            raise PendingResult("The viewer is still processing the command. Read the result in a later cell.")
        if self._response["ok"]:
            value = self._response.get("value")
            return self._decode(value) if self._decode else value
        error = self._response["error"]
        raise CommandError(error["code"], error["message"], error.get("details"))

    def display(self):
        """Display the result when it arrives and return the IPython display handle."""
        from IPython.display import display

        if self.done():
            return display(self._display_content(), display_id=True)
        handle = display("VibeMol command pending…", display_id=True)
        if handle is not None:
            self.add_done_callback(lambda future: handle.update(future._display_content()))
        return handle

    def _display_content(self):
        try:
            return self.result()
        except CommandError as error:
            return f"VibeMol {error.code}: {error.message}"

    def add_done_callback(self, fn: Callable[[CommandFuture], None]) -> None:
        if self.done():
            self._notify(fn)
        else:
            self._callbacks.append(fn)

    def _notify(self, fn):
        try:
            fn(self)
        except Exception:
            logging.getLogger(__name__).exception("VibeMol command callback failed")

    def _complete(self, response):
        self._response = response
        callbacks, self._callbacks = self._callbacks, []
        for callback in callbacks:
            self._notify(callback)


def _viewer_url(url, source, local_port):
    if url is None:
        if source == "web":
            url = "https://vibemol.org/"
        elif source == "local":
            port = int(local_port)
            if not 1 <= port <= 65535:
                raise ValueError("local_port must be between 1 and 65535")
            url = f"http://localhost:{port}/"
        else:
            raise ValueError("source must be 'web' or 'local'")
    if not isinstance(url, str):
        raise ValueError("VibeMol requires an absolute http(s) URL")
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname:
        raise ValueError("VibeMol requires an absolute http(s) URL")
    # Accessing port also checks the port syntax and range.
    if parsed.port == 0:
        raise ValueError("VibeMol requires a nonzero URL port")
    return url


def _valid_response(result):
    if not isinstance(result, dict):
        return False
    if result.get("ok") is True:
        return True
    error = result.get("error")
    return (result.get("ok") is False and isinstance(error, dict)
            and isinstance(error.get("code"), str) and isinstance(error.get("message"), str))


def _enclosed(percent):
    """Pass None on: it asks for the default percentage."""
    return {} if percent is _UNSET else {"enclosedPercent": percent}


def _provided(params):
    return {key: value for key, value in params.items() if value is not None}


def _figure_image(value):
    if isinstance(value, dict) and value.get("mime") == "image/svg+xml":
        from IPython.display import SVG

        try:
            text = b64decode(value["dataBase64"], validate=True).decode("utf-8")
            return SVG(data=text)
        except (KeyError, TypeError, ValueError) as exc:
            raise CommandError("invalid-result", "Malformed SVG Figure response") from exc
    return _png_image(value)


def _png_image(value):
    from IPython.display import Image

    try:
        if value["mime"] != "image/png":
            raise ValueError("snapshot MIME type")
        data = b64decode(value["dataBase64"], validate=True)
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError("snapshot PNG signature")
    except (KeyError, TypeError, ValueError) as exc:
        raise CommandError("invalid-result", "Malformed PNG snapshot response") from exc
    return Image(data=data, format="png")


class Viewer(anywidget.AnyWidget):
    """Display a VibeMol workspace and mirror its selection into the kernel.

    Commands run one at a time in the order sent. Adapters can check
    `Viewer.sequential_commands` for this guarantee. The kernel processes
    replies after the current cell finishes. Read results in a later cell,
    register a done callback, or use `future.display()`.
    """

    _esm = Path(__file__).parent / "static" / "widget.js"
    sequential_commands = True

    url = traitlets.Unicode("https://vibemol.org/").tag(sync=True)
    height = traitlets.Int(640, min=1).tag(sync=True)
    token = traitlets.Unicode().tag(sync=True)
    ready = traitlets.Bool(False).tag(sync=True)
    app_info = traitlets.Dict().tag(sync=True)
    selection = traitlets.Dict(default_value=None, allow_none=True).tag(sync=True)
    calculations = traitlets.Dict(default_value=None, allow_none=True).tag(sync=True)
    last_error = traitlets.Dict(default_value=None, allow_none=True).tag(sync=True)

    def __init__(self, *, url=None, source="web", local_port=8000, height=640):
        self._next_request = count(1)
        self._queue: deque[tuple[dict, CommandFuture]] = deque()
        self._in_flight: tuple[dict, CommandFuture] | None = None
        self._dispatching = False
        self._frontend_attached = False
        super().__init__(url=_viewer_url(url, source, local_port), height=height, token=secrets.token_urlsafe(32))
        self.on_msg(self._handle_viewer_message)

    def run(self, command: str, **params) -> CommandFuture:
        """Queue a command and return a handle for a later cell."""
        return self._run(command, params)

    def _run(self, command, params, *, decode=None):
        if not isinstance(command, str):
            raise TypeError("command must be a string")
        future = CommandFuture(decode)
        if self.last_error and self.last_error.get("code") == "incompatible":
            future._complete({"ok": False, "error": self.last_error})
            return future
        id_ = str(next(self._next_request))
        request = {"kind": "request", "id": id_, "command": command, "params": params}
        self._queue.append((request, future))
        self._dispatch_next()
        return future

    def load(self, *files, clear_first=True, **options) -> CommandFuture:
        """Load paths, file dictionaries, or (name, text) pairs in one command."""
        if not files:
            raise ValueError("At least one file must be provided.")
        records = [record for spec in files for record in normalize_embed_files(spec, encoding="utf-8")]
        options.setdefault("clearFirst", bool(clear_first))
        return self.run("files.load", files=records, options=options)

    def build_catalog(self) -> CommandFuture:
        """List available fragments and molecules in the Build catalog."""
        return self.run("build.catalog")

    def build_sites(self, **request) -> CommandFuture:
        """List attachment sites for an anchor in the specified system."""
        return self.run("build.sites", **request)

    def validate_build(self, **request) -> CommandFuture:
        """Predict a Build operation without changing the structure or history."""
        return self.run("build.validate", **request)

    def apply_build(self, **request) -> CommandFuture:
        """Apply one Build operation and return the full receipt with the next context."""
        return self.run("build.apply", **request)

    def translate(self, selector, delta) -> CommandFuture:
        """Move the atoms matching a selection predicate by a vector in angstroms."""
        return self.run("edit.translate", selector=selector, delta=list(delta))

    def copy_selection(self, selector) -> CommandFuture:
        """Copy matching atoms into a selection envelope for insertSelection."""
        return self.run("edit.copySelection", selector=selector)

    def load_results(self, doc, *, clear_first=True) -> CommandFuture:
        """Validate and load a v1 or v2 results document through the file command.

        Loading v2 requires VibeMol 0.10.25 or later.
        """
        text = dumps(doc)
        return self.load((f"{doc['title']}.vibemol.json", text), clear_first=clear_first)

    def describe_results(self) -> CommandFuture:
        """Read states, transitions, and vector visibility for the active results file.

        For v2 files, the readback also includes stages, energy records and
        the browser validation report.
        """
        return self.run("results.describe")

    def _result_vector(self, command, quantity, state, transition) -> CommandFuture:
        params = {"state": state}
        if transition is not None:
            params["from"], params["to"] = transition
        return self.run(command, quantity=quantity, **_provided(params))

    def show_result(self, quantity, *, state=None, transition=None) -> CommandFuture:
        """Show forces or a dipole for a state, or a dipole for a (from, to) transition."""
        return self._result_vector("results.show", quantity, state, transition)

    def hide_result(self, quantity, *, state=None, transition=None) -> CommandFuture:
        """Hide a results vector set and keep it available in the outliner."""
        return self._result_vector("results.hide", quantity, state, transition)

    def list_vibrations(self) -> CommandFuture:
        """List the active structure's normal modes and playback settings."""
        return self.run("vibrations.list")

    def set_vibration(self, **kwargs) -> CommandFuture:
        """Set mode, amplitude, speed, playing, or displacement arrow visibility."""
        return self.run("vibrations.set", **kwargs)

    def set_mode(self, mode: str) -> CommandFuture:
        """Resolve when the requested mode is applied.

        View, Measure, Edit and Calculations preserve the camera pose unless
        Edit reveals a hidden target. This command runs in order with the
        other viewer commands. Read the result in a later cell, register a
        done callback, or use `future.display()`.
        """
        return self.run("view.setMode", mode=mode)

    def orbitals(self) -> CommandFuture:
        """List orbitals for the active Molden source."""
        return self.run("orbitals.list")

    def show_orbitals(self, indices, exclusive: bool = True) -> CommandFuture:
        """Present Molden orbitals by one-based index in the current mode."""
        return self.run("orbitals.show", indices=list(indices), exclusive=exclusive)

    def hide_orbitals(self, indices=None) -> CommandFuture:
        """Hide selected one-based indices, or all orbitals when omitted."""
        return self.run("orbitals.hide", **({} if indices is None else {"indices": list(indices)}))

    def configure_orbitals(self, indices=None, iso=None, opacity=None, *, enclosed_percent=_UNSET) -> CommandFuture:
        """Configure selected orbitals, defaulting to the currently visible set.

        enclosed_percent sets the isovalue from the share of the electron inside. None is the default, 85.
        """
        params = {"indices": None if indices is None else list(indices), "iso": iso, "opacity": opacity}
        return self.run("orbitals.configure", **_provided(params), **_enclosed(enclosed_percent))

    def measurements(self) -> CommandFuture:
        """List measurements, raw values and formatted labels on the focused structure."""
        return self.run("measure.list")

    def measure_value(self, atom_ids) -> CommandFuture:
        """Compute a distance, angle or dihedral without adding it to the list."""
        return self.run("measure.value", atomIds=list(atom_ids))

    def add_measurement(self, atom_ids) -> CommandFuture:
        """Add one measurement using two to four ordered atom IDs."""
        return self.run("measure.add", atomIds=list(atom_ids))

    def remove_measurement(self, measurement_id) -> CommandFuture:
        """Remove a measurement by its ID."""
        return self.run("measure.remove", id=measurement_id)

    def clear_measurements(self) -> CommandFuture:
        """Clear the focused structure's measurement list."""
        return self.run("measure.clear")

    def configure_measurements(self, *, units=None, decimals=None) -> CommandFuture:
        """Format distances in angstrom or bohr and labels with zero to six decimals."""
        return self.run("measure.configure", **_provided({"units": units, "decimals": decimals}))

    def surfaces(self) -> CommandFuture:
        """List grid and orbital surfaces across the workspace."""
        return self.run("surfaces.list")

    def configure_surface(self, surface_id, *, visible=None, iso=None, auto_iso=None, enclosed_percent=_UNSET,
                          opacity=None, color_scheme=None, pos_color=None, neg_color=None) -> CommandFuture:
        """Edit one surface using an ID from surfaces or figure_targets.

        enclosed_percent sets the isovalue from the share of the electrons inside, 1 to 99.
        None is the default: 85 for an orbital, 95 for a density.
        """
        return self.run("surfaces.configure", id=surface_id, **_provided({
            "visible": visible, "iso": iso, "autoIso": auto_iso, "opacity": opacity,
            "colorScheme": color_scheme, "posColor": pos_color, "negColor": neg_color,
        }), **_enclosed(enclosed_percent))

    def scenes(self) -> CommandFuture:
        """List scenes in outliner order with source IDs and available data."""
        return self.run("scene.list")

    def scene_look(self, key) -> CommandFuture:
        """Read a scene's effective colours, sources and element counts."""
        return self.run("scene.look", key=key)

    def set_scene_look(self, key, *, colors=_UNSET, element_colors=None) -> CommandFuture:
        """Set a scene scheme or swatches. Pass None for a scheme or colour to inherit."""
        params = {}
        if colors is not _UNSET:
            params["colors"] = colors
        if element_colors is not None:
            params["elementColors"] = list(element_colors)
        return self.run("scene.setLook", key=key, **params)

    def set_scene_visible(self, key, visible) -> CommandFuture:
        """Show or hide one scene without focusing it or changing its siblings."""
        return self.run("scene.setVisible", key=key, visible=visible)

    def activate_scene(self, key, solo=False) -> CommandFuture:
        """Focus a scene, optionally hiding all other scenes."""
        return self.run("scene.activate", key=key, solo=solo)

    def set_pose(self, position=None, target=None, up=None, zoom=None, orbit=None, reset=False) -> CommandFuture:
        """Position the camera, then optionally orbit by azimuth and elevation in degrees."""
        vectors = {k: list(v) for k, v in (("position", position), ("target", target), ("up", up)) if v is not None}
        return self.run("view.pose", **vectors, **_provided({"zoom": zoom, "orbit": orbit, "reset": reset}))

    def looks(self) -> CommandFuture:
        """List built-in looks and the current style and color references."""
        return self.run("looks.list")

    def apply_look(self, style=None, colors=None) -> CommandFuture:
        """Apply a style, a color scheme or both by built-in ID."""
        return self.run("looks.apply", **_provided({"style": style, "colors": colors}))

    def figure_targets(self) -> CommandFuture:
        """List the Figure composer's panels and device limits."""
        return self.run("figure.targets")

    def export_figure(self, targets=None, **options) -> CommandFuture:
        """Compose a Figure grid and return a future for an IPython Image or SVG."""
        if targets is not None:
            options["targets"] = list(targets)
        return self._run("figure.export", options, decode=_figure_image)

    def load_example(self, id, clear_first=True) -> CommandFuture:
        """Load one of the bundled example datasets."""
        return self.run("files.importExample", id=id, clearFirst=clear_first)

    def load_pubchem(self, query=None, cid=None, clear_first=False) -> CommandFuture:
        """Load a 3D compound by name or positive CID, appending by default."""
        return self.run("files.importPubChem", **_provided({"query": query, "cid": cid, "clearFirst": clear_first}))

    def clear(self) -> CommandFuture:
        """Clear the workspace and Undo history without asking for confirmation."""
        return self.run("session.clear")

    def configure_grid(self, spacing=None, padding=None) -> CommandFuture:
        """Set the active orbital grid spacing or padding in angstroms."""
        return self.run("orbitals.configureGrid", **_provided({"spacing": spacing, "padding": padding}))

    def reset_vibration(self) -> CommandFuture:
        """Stop playback and return the active structure to equilibrium."""
        return self.run("vibrations.reset")

    def set_view(self, axis=None, fit=True, projection=None) -> CommandFuture:
        """Set camera orientation, framing, and projection."""
        return self.run("view.set", **_provided({"axis": axis, "fit": fit, "projection": projection}))

    def snapshot(self, width=None, height=None) -> CommandFuture:
        """Return a future whose result is an IPython PNG image."""
        return self._run("view.snapshot", _provided({"width": width, "height": height}), decode=_png_image)

    def set_atom_vectors(self, name, values, color, scale=None, max_length=None, atomic_numbers=None) -> CommandFuture:
        """Set one vector per atom. Pass array data in the current atom order."""
        values = values.tolist() if hasattr(values, "tolist") else [list(row) for row in values]
        if atomic_numbers is not None:
            atomic_numbers = atomic_numbers.tolist() if hasattr(atomic_numbers, "tolist") else list(atomic_numbers)
        params = {"scale": scale, "maxLength": max_length, "atomicNumbers": atomic_numbers}
        return self.run("vectors.setAtoms", name=name, values=values, color=color, **_provided(params))

    def set_arrow(self, name, vector, color, scale=None, length=None, origin=None, heads="tip") -> CommandFuture:
        """Set a center-of-mass arrow, or anchor it at an explicit world point."""
        params = {"scale": scale, "length": length, "heads": heads}
        if origin is not None:
            params.update(anchor="point", origin=list(origin))
        return self.run("vectors.setArrow", name=name, vector=list(vector), color=color, **_provided(params))

    def show_vectors(self, names=None) -> CommandFuture:
        """Show named vector sets and free arrows, or all when names is omitted."""
        return self.run("vectors.show", **({} if names is None else {"names": list(names)}))

    def hide_vectors(self, names=None) -> CommandFuture:
        """Hide named vector sets and free arrows, or all when names is omitted."""
        return self.run("vectors.hide", **({} if names is None else {"names": list(names)}))

    def remove_vectors(self, name) -> CommandFuture:
        """Remove one atom vector set or free arrow."""
        return self.run("vectors.remove", name=name)

    def clear_vectors(self) -> CommandFuture:
        """Remove all vector sets and free arrows from the active structure."""
        return self.run("vectors.clear")

    def _dispatch_next(self):
        if self._dispatching:
            return
        self._dispatching = True
        try:
            # A synchronous send error frees the slot. Drain those failures
            # in this loop so a long queue does not recurse through _finish.
            while self._in_flight is None and self._queue:
                self._in_flight = self._queue.popleft()
                request, _ = self._in_flight
                self._send_request(request)
        finally:
            self._dispatching = False

    def _send_request(self, request):
        try:
            self.send(request)
        except (TypeError, ValueError) as exc:
            self._finish(request["id"], {"ok": False, "error": {"code": "failed", "message": str(exc)}})

    def _finish(self, id_, result):
        if self._in_flight is None:
            return
        request, future = self._in_flight
        if request["id"] != id_:
            return
        self._in_flight = None
        future._complete(result)
        self._dispatch_next()

    def _handle_viewer_message(self, _widget, message, _buffers):
        if not isinstance(message, dict):
            return
        kind = message.get("kind")
        if kind == "frontend-attached":
            # A request from the creation cell can arrive before the ESM is
            # listening. Replay only the in-flight request on first attach.
            replay = self._in_flight if not self._frontend_attached else None
            self._frontend_attached = True
            self.send({"kind": "frontend-sync"})
            if replay is not None and self._in_flight is replay:
                self._send_request(replay[0])
        elif kind == "ready":
            info = message.get("info", {})
            if not isinstance(info, dict):
                info = {}
            self.app_info = info
            version = info.get("commandVersion")
            self.ready = type(version) is int and version == 1
            if self.ready:
                self.last_error = None
            else:
                error = {"code": "incompatible", "message": "The viewer does not support command registry version 1",
                         "details": {"commandVersion": version}}
                self.last_error = error
                pending, self._queue = self._queue, deque()
                if self._in_flight is not None:
                    pending.appendleft(self._in_flight)
                    self._in_flight = None
                for _, future in pending:
                    future._complete({"ok": False, "error": error})
        elif kind == "response" and isinstance(message.get("id"), str):
            result = message.get("result")
            if not _valid_response(result):
                result = {"ok": False, "error": {"code": "invalid-result", "message": "Malformed command response"}}
            self._finish(message["id"], result)
