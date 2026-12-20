"""Local files and browser-independent Results tools."""

from base64 import b64decode, b64encode
import json
import mimetypes
import os
from pathlib import Path
import tempfile

from jsonschema import Draft202012Validator
import mcp.types as t

from .. import results
from ..results.__main__ import _read
from .tools import LOCAL_NAMES

MAX_BYTES = 50_000_000
PROFILES = {
    "kit": results.KIT_CAPABILITIES,
    "browser-core": results.BROWSER_CORE_CAPABILITIES,
    "browser": results.BROWSER_CAPABILITIES,
}
OFFLINE = {"results_check", "results_summary"}
PATH = {"type": "string", "minLength": 1}


def _tool(name, title, description, properties, required):
    return t.Tool(
        name=name, title=title, description=description,
        input_schema={"type": "object", "properties": properties,
                      "required": required, "additionalProperties": False},
        annotations=t.ToolAnnotations(title=title, read_only_hint=name in OFFLINE,
                                      destructive_hint=name not in OFFLINE, open_world_hint=False),
    )


def local_tools(commands):
    tools = [
        _tool("results_check", "Validate a Results file",
              "Check a local file with the Python kit. Returns the complete validation report.",
              {"path": PATH, "profile": {"type": "string", "enum": list(PROFILES), "default": "kit"},
               "mode": {"type": "string", "enum": ["strict", "interactive"], "default": "strict"}},
              ["path"]),
        _tool("results_summary", "Summarize a Results file",
              "Read states, energies, transitions, orbital sets and analysis blocks without a browser.",
              {"path": PATH}, ["path"]),
    ]
    if commands is not None:
        options = commands["files_load"]["params"]["properties"]["options"]
        tools += [
            _tool("local_open_files", "Open local files",
                  "Load 1–16 paths, up to 50 MB total. Set options.units for unattended XYZ loads.",
                  {"paths": {"type": "array", "minItems": 1, "maxItems": 16, "items": PATH},
                   "options": options}, ["paths"]),
            _tool("local_save_export", "Save an export",
                  "Run a read-only registry tool and write its untruncated result. "
                  "Specify overwrite only when replacing a file is intended.",
                  {"tool": {"type": "string", "enum": [k for k, v in commands.items() if not v["mutates"]]},
                   "arguments": {"type": "object"}, "path": PATH,
                   "overwrite": {"type": "boolean", "default": False}},
                  ["tool", "arguments", "path"]),
        ]
    return tools


def summary(path):
    doc = json.loads(path.read_text(encoding="utf-8"))
    results.validate(doc)
    orbitals = doc.get("orbitals", {})
    return {
        "title": doc.get("title"), "version": doc["version"], "units": doc.get("units"),
        "states": [{k: v for k, v in s.items() if k not in ("gradient", "hessian")}
                   for s in doc.get("states", [])],
        "transitions": doc.get("transitions", []),
        "orbitalSets": [{k: v for k, v in s.items() if k != "coefficients"}
                        for s in orbitals.get("sets", [])],
        "blockRevisions": doc.get("blockRevisions", {}),
        "spectra": orbitals.get("spectra", []),
        "properties": doc.get("properties", {}),
    }


def _payload(value):
    if isinstance(value, dict) and "dataBase64" in value:
        return b64decode(value["dataBase64"], validate=True)
    if not isinstance(value, str):
        value = json.dumps(value, ensure_ascii=False, allow_nan=False)
    return value.encode("utf-8")


def save(path, value, overwrite):
    data = _payload(value)
    # Publish complete files only. Replacing a name never truncates a hard link.
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        temp = Path(handle.name)
        try:
            handle.write(data)
            handle.close()
            if overwrite:
                os.replace(temp, path)
            else:
                os.link(temp, path)
        finally:
            temp.unlink(missing_ok=True)
    saved = {"path": str(path), "bytes": len(data)}
    if isinstance(value, dict) and str(value.get("mime", "")).startswith("image/"):
        saved.update(width=value["width"], height=value["height"])
    return saved


class LocalTools:
    def __init__(self, roots, commands):
        self.roots = [Path(root).expanduser().resolve(strict=True) for root in roots or [Path.cwd()]]
        if not all(p.is_dir() for p in self.roots):
            raise ValueError("--root must name a directory")
        self.commands = commands
        self.tools = local_tools(commands)
        self.validators = {tool.name: Draft202012Validator(tool.input_schema) for tool in self.tools}
        if commands is not None and set(self.validators) != LOCAL_NAMES:
            raise ValueError("Local tools and reserved names differ")

    def resolve(self, name, *, output=False):
        candidate = (self.roots[0] / Path(name).expanduser()).resolve()
        if not any(candidate.is_relative_to(root) for root in self.roots):
            raise ValueError(f"Path outside allowed roots: {', '.join(map(str, self.roots))}")
        if not (output and not candidate.exists()) and not candidate.is_file():
            raise ValueError(f"Expected a regular file: {candidate}")
        return candidate

    def files(self, paths):
        remaining = MAX_BYTES
        records = []
        for name in paths:
            path = self.resolve(name)
            with path.open("rb") as stream:
                data = stream.read(remaining + 1)
            remaining -= len(data)
            if remaining < 0:
                raise ValueError("Files exceed the 50 MB total limit")
            mime = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            record = {"name": path.name, "mimeType": mime}
            try:
                if b"\0" in data:
                    raise UnicodeError
                record["text"] = data.decode("utf-8")
            except UnicodeError:
                record["base64"] = b64encode(data).decode("ascii")
            records.append(record)
        return records

    async def call(self, name, args, browser):
        problem = next(self.validators[name].iter_errors(args), None)
        if problem:
            raise ValueError(problem.message)
        if name == "local_open_files":
            return await browser.run("files.load", {"files": self.files(args["paths"]),
                                                    "options": args.get("options", {})})
        if name == "local_save_export":
            command = self.commands[args["tool"]]
            if command["mutates"]:
                raise ValueError("Only read-only registry tools can be saved")
            path = self.resolve(args["path"], output=True)
            overwrite = args.get("overwrite", False)
            if path.exists() and not overwrite:
                raise FileExistsError(f"File exists: {path}. Specify overwrite to replace it.")
            reply = await browser.run(command["id"], args["arguments"])
            if not reply["ok"]:
                return reply
            value = save(path, reply["value"], overwrite)
        elif name == "results_check":
            value = _read(self.resolve(args["path"]), args.get("mode", "strict"),
                          PROFILES[args.get("profile", "kit")])
        else:
            value = summary(self.resolve(args["path"]))
        return {"ok": True, "value": value}
