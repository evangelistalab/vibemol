# Drive VibeMol with an MCP client

Give your agent a folder of molecular files and ask it to inspect a calculation, build a molecule or return a figure. `vibemol-mcp` starts a separate Chromium workspace with a temporary profile. It connects to your client over standard input and output. Your own tabs and browser profile stay separate.

For [validation without a browser](#check-a-file-offline), use `--offline`. See the recorded [Results analysis](mcp-sessions/analysis.md) and [molecule build](mcp-sessions/build.md) for actual calls and images.

## Install

Use Python 3.11 or newer and Git. The server ships in the optional `mcp` extra of the Python package. The commands below install the release from its Git tag. There is no PyPI release.

### pip

Run these commands in a virtual environment.

```sh
python -m pip install "vibemol-widget[mcp] @ git+https://github.com/evangelistalab/vibemol@v0.11.1#subdirectory=python"
python -m playwright install chromium
vibemol-mcp --check
```

### uvx

Use the same package reference for both commands so that Playwright can find the browser it installed.

```sh
package="vibemol-widget[mcp] @ git+https://github.com/evangelistalab/vibemol@v0.11.1#subdirectory=python"
uvx --from "$package" playwright install chromium
uvx --from "$package" vibemol-mcp --check
```

A successful `--check` exits with status 0 and prints the package, MCP SDK, Playwright and browser versions, URL, app and command versions, command count and Build catalog size to stderr. Expect command version 1, 57 commands and 50 catalog entries on the standard release. Only protocol messages go to stdout. If Chromium is missing, install it as above or try `--channel chrome` with an installed Chrome.

## Connect a client

Choose a working directory containing only files you want to make available to the agent. The examples use absolute paths because a desktop client can have a different working directory and PATH from your terminal.

### Claude Code

From the project directory, register a local stdio server using the pip installation. On macOS or Linux, `command -v` finds the executable in the active environment.

```sh
claude mcp add --transport stdio --scope local vibemol -- "$(command -v vibemol-mcp)" --root "$PWD"
claude mcp list
```

Check the connection in Claude Code with `/mcp`. The option order follows the [Claude Code MCP guide](https://code.claude.com/docs/en/mcp), checked on 2026-12-19.

### Claude Desktop

In **Settings → Developer → Edit Config**, add the `vibemol` entry under `mcpServers`, keeping your other entries. Replace both absolute paths. Find the executable with `command -v uvx` on macOS or `where.exe uvx` on Windows. Run the uvx Chromium install above once, then restart Claude Desktop after saving.

```json
{
  "mcpServers": {
    "vibemol": {
      "command": "/absolute/path/to/uvx",
      "args": [
        "--from",
        "vibemol-widget[mcp] @ git+https://github.com/evangelistalab/vibemol@v0.11.1#subdirectory=python",
        "vibemol-mcp",
        "--root",
        "/absolute/path/to/molecules"
      ]
    }
  }
}
```

With pip, set `command` to the absolute path of `vibemol-mcp` and keep only `--root` and its directory in `args`. The [Claude Desktop local server guide](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop) and [MCP local configuration guide](https://modelcontextprotocol.io/docs/develop/connect-local-servers) were checked on 2026-12-19.

## Try a first task

Put `water.xyz` in the allowed folder. Ask the client to open it in angstroms, fit the molecule and return a 640 × 480 PNG. The underlying tool calls use the [command parameters](commands.md) directly.

| Tool | Arguments |
| --- | --- |
| `local_open_files` | `{"paths":["water.xyz"],"options":{"units":"angstrom"}}` |
| `view_set` | `{"fit":true}` |
| `view_snapshot` | `{"width":640,"height":480}` |
| `local_save_export` | `{"tool":"view_snapshot","arguments":{"width":640,"height":480},"path":"water.png"}` |

## Check a file offline

Run `vibemol-mcp --check --offline` to check the installation without starting a browser. To provide just the two Results tools, add `--offline` to the server arguments in your client, keeping `--root`. This mode needs the Python extra but no Chromium download. Browser startup failures otherwise stop the server. The server never silently switches modes.

| Tool | Inputs and result |
| --- | --- |
| `results_check` | Pass `path` to get the Python kit's diagnostic report. Choose `profile` from `kit` (default), `browser-core` or `browser` and `mode` from `strict` (default) or `interactive`. Inspect `conforms` and `diagnostics` even when the tool succeeds. |
| `results_summary` | Pass `path` for states, energies, transitions, orbital sets and available analysis blocks. Use `results_check` first on a suspect document. |

## Tools and results

The browser server generates tools at startup from `VibeMolCommands.list()`. Dots in command IDs become underscores. For example, `orbitals.show` becomes `orbitals_show`. Each tool keeps the command's title and input schema. Annotations identify reads, commands that reset Undo history and the external PubChem lookup. Check the [Undo rules](commands.md) before modifying a scene. The server adds no commands to the app.

A client has one page. Calls run in order. A lost page gets one fresh workspace on the next call and the result includes `workspaceReset: true`. Reload the file before continuing. Commands that time out after 60 seconds return an error. The server does not replay writes. If it dismisses a dialog, the result includes `dialog` with its type and message.

In addition to the two Results tools, browser mode supplies two local tools.

- `local_open_files` takes 1–16 `paths` totaling at most 50 MB, plus optional `files.load` options. Choose `units` explicitly for unattended XYZ loads.
- `local_save_export` runs a read-only registry `tool` with `arguments` and writes its full output to `path`. It saves decoded image bytes, plain strings or JSON. It returns the path, byte count and image dimensions when applicable. Existing files require `overwrite: true`.

Tools return JSON as text and structured content. Scalars and arrays appear under `value`. PNGs arrive as image content with metadata. For SVGs use `local_save_export` to save the file. Above 100,000 JSON characters, the text includes a 2,000-character preview and the full length, and structured content reports truncation. Registry errors carry their code, message and details with the MCP error flag. Server exceptions use `server-error`.

## Options and privacy

| Option | Behavior |
| --- | --- |
| `--url URL` | Load a trusted VibeMol page, normally `https://vibemol.org/`. To use a local deployment, pass e.g. `http://127.0.0.1:8000/`. |
| `--show` | Show the private browser window. The default is headless. |
| `--viewport WxH` | Set the page size, normally 1024×768. With no dimensions `view_snapshot` uses the canvas size, which was 804×712 in the default layout tested. Request another size with `width` and `height`, each up to 4096 pixels. |
| `--channel NAME` | Use an installed browser channel such as `chrome`. |
| `--root DIR` | Allow reads and writes within this directory. Repeat for more roots. Defaults to the working directory. Relative paths start at the first root. Resolved paths, including symlink targets, must remain within an allowed root. |
| `--check` | Diagnose startup on stderr and exit. |
| `--offline` | Start only the two local Results tools. Compatible with `--check`. |

File contents opened in VibeMol stay in the local browser for processing. The server does not publish files. The page runs code from the selected URL and the MCP client receives requested data and images. Use a trusted deployment and review the client's data policy. The browser blocks requests to Google Tag Manager and Google Analytics. Other network requests are allowed, including `files_importPubChem` lookups at PubChem.

Save work before disconnecting. Closing the client's stdin stream closes Chromium, stops Playwright and removes the temporary profile. On macOS and Linux, SIGINT and SIGTERM do the same. Clean shutdown on Windows relies on the client closing stdin.
