"""Expose one workspace and its local-file tools over MCP stdio."""

import asyncio

import mcp.types as t
from mcp.server import Server
from mcp.server.stdio import stdio_server

from .. import __version__
from .local import LocalTools
from .notes import INSTRUCTIONS
from .tools import registry_tools, result


def create_server(browser, roots):
    commands, tools = registry_tools(browser.commands) if browser else (None, [])
    local = LocalTools(roots, commands)
    lock = asyncio.Lock()

    async def list_tools(ctx, params):
        return t.ListToolsResult(tools=tools + local.tools)

    async def call_tool(ctx, params):
        async with lock:
            if browser:
                browser.dialog = None
                browser.reset = False
            try:
                name, args = params.name, params.arguments or {}
                if name in local.validators:
                    reply = await local.call(name, args, browser)
                elif commands and name in commands:
                    reply = await browser.run(commands[name]["id"], args)
                else:
                    raise ValueError(f"Unknown tool {name}")
                return result(reply, dialog=browser and browser.dialog, reset=browser and browser.reset)
            except Exception as exc:
                error = {"code": "server-error", "message": str(exc) or type(exc).__name__}
                return result({"ok": False, "error": error},
                              dialog=browser and browser.dialog, reset=browser and browser.reset)

    instructions = INSTRUCTIONS if browser else "Validate with results_check or inspect with results_summary."
    return Server("vibemol", version=__version__, instructions=instructions,
                  on_list_tools=list_tools, on_call_tool=call_tool)


async def serve(server):
    async with stdio_server() as (read, write):
        await server.run(read, write, server.create_initialization_options())
