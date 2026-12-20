"""Translate registry descriptors and command envelopes to MCP values."""

import json

import mcp.types as t

from .notes import NOTES

TEXT_LIMIT = 100_000
PREVIEW = 2_000
LOCAL_NAMES = {"local_open_files", "local_save_export", "results_check", "results_summary"}


def registry_tools(descriptors):
    commands, tools = {}, []
    for descriptor in descriptors:
        name = descriptor["id"].replace(".", "_")
        if name in commands or name in LOCAL_NAMES:
            raise ValueError(f"Duplicate MCP tool name: {name}")
        commands[name] = descriptor
        title = descriptor["title"]
        tools.append(t.Tool(
            name=name, title=title, description=" ".join(filter(None, (title, NOTES.get(name)))),
            input_schema=descriptor["params"],
            annotations=t.ToolAnnotations(
                title=title, read_only_hint=not descriptor["mutates"],
                destructive_hint=descriptor["undo"] == "reset",
                open_world_hint=descriptor["id"] == "files.importPubChem",
            ),
        ))
    return commands, tools


def result(reply, *, dialog=None, reset=False):
    error = not reply["ok"]
    value = reply["error"] if error else reply.get("value")
    payload = dict(value) if isinstance(value, dict) else {"value": value}
    parts = []
    if not error and "dataBase64" in payload and str(payload.get("mime", "")).startswith("image/"):
        mime = payload["mime"]
        data = payload.pop("dataBase64")
        if mime == "image/png":
            parts.append(t.ImageContent(type="image", data=data, mime_type=mime))
        else:
            payload["note"] = "Use local_save_export to write this image to a file."
    if dialog:
        payload["dialog"] = dialog
    if reset:
        payload["workspaceReset"] = True
    text = json.dumps(payload, ensure_ascii=False, allow_nan=False)
    if len(text) > TEXT_LIMIT:
        payload = {"truncated": True, "length": len(text)}
        text = f"{text[:PREVIEW]}\nTruncated ({len(text)} characters). Use local_save_export for the full result."
    parts.append(t.TextContent(type="text", text=text))
    return t.CallToolResult(content=parts, structured_content=payload, is_error=error)
