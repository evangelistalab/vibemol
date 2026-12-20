# Build and check a water molecule

The agent began with an empty workspace. That explains the `NO_SYSTEM` reply from `edit_context`. It validated a new system with automatic hydrogen adjustment before committing the same request. The geometry comes from the builder, without energy optimization.

## Agent answer

I built H₂O from an oxygen atom with automatic hydrogen adjustment. The structure export confirms one oxygen, two hydrogens and two single O–H bonds. All three formal charges are zero. Here is the [800 × 520 snapshot](build-9.png) of the starting geometry.

![Water in the VibeMol viewport](build-9.png)

## Recording

Codex, the AI agent, chose the tools and arguments interactively and wrote the final answer. A Python client script relayed those calls to the MCP server over stdio and recorded the replies.

The [complete transcript](build.json) contains the tool arguments, structured results and final answer. The client verified the JSON text against each structured result and saved the original PNG bytes. The Python MCP SDK connected over stdio to vibemol-mcp 0.11.0 with the repository as its allowed root. The locally served app still reported 0.10.35 before the release stamp.

### Private Chromium workspace

| Tool | Arguments | Outcome |
| --- | --- | --- |
| `app_info` | `{}` | OK |
| `edit_enter` | `{"tool":"build"}` | OK |
| `edit_context` | `{}` | rejected |
| `build_validate` | `{"operation":"placeAtom","element":"O","position":[0,0,0],"system":{"new":true},"hydrogens":"adjust","warnings":"allow"}` | OK |
| `build_apply` | `{"operation":"placeAtom","element":"O","position":[0,0,0],"system":{"new":true},"hydrogens":"adjust","warnings":"allow"}` | OK |
| `structure_export` | `{}` | OK |
| `view_setMode` | `{"mode":"view"}` | OK |
| `view_set` | `{"axis":"+z","fit":true,"projection":"orthographic"}` | OK |
| `view_snapshot` | `{"width":800,"height":520}` | [PNG](build-9.png) |
