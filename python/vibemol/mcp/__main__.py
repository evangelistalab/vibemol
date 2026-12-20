"""Command line for the VibeMol MCP server."""

import argparse
import asyncio
from importlib.metadata import version
import os
import re
import signal
import sys
from urllib.parse import urlsplit

from .. import __version__
from .browser import Browser
from .local import OFFLINE
from .server import create_server, serve


def viewport(value):
    match = re.fullmatch(r"([1-9]\d*)[xX]([1-9]\d*)", value)
    if not match:
        raise argparse.ArgumentTypeError("Expected WxH, for example 1024x768")
    return tuple(map(int, match.groups()))


class Shutdown:
    """Signals and EOF share a single task, including while cleanup is awaiting I/O."""

    def __init__(self, browser):
        self.browser = browser
        self.task = None

    def schedule(self, code):
        if self.task is None:
            self.task = asyncio.create_task(self._finish(code))
        return self.task

    async def _finish(self, code):
        try:
            if self.browser:
                await self.browser.close()
        except Exception as exc:
            print(f"vibemol-mcp cleanup failed: {exc!r}", file=sys.stderr, flush=True)
        finally:
            # The SDK's blocking stdin reader can outlive task cancellation.
            os._exit(code)


async def diagnose(browser):
    versions = f"vibemol-widget {__version__}, mcp {version('mcp')}, Playwright {version('playwright')}"
    if browser is None:
        print(f"{versions}. Offline tools: {', '.join(sorted(OFFLINE))}", file=sys.stderr, flush=True)
        return
    reply = await browser.run("build.catalog", {})
    if not reply["ok"]:
        raise RuntimeError(reply["error"]["message"])
    count = len(reply["value"]["value"])
    print(
        f"{versions}. {browser.channel or 'Chromium'} {browser.context.browser.version} "
        f"at {browser.url}. VibeMol {browser.info['appVersion']}, "
        f"commandVersion {browser.info['commandVersion']}, {len(browser.commands)} commands, "
        f"{count} catalog entries.", file=sys.stderr, flush=True,
    )


async def run(args):
    browser = None if args.offline else Browser(args.url, args.viewport, show=args.show, channel=args.channel)
    shutdown = Shutdown(browser)
    loop = asyncio.get_running_loop()
    if sys.platform == "win32":
        signal.signal(signal.SIGINT, lambda sig, frame: loop.call_soon_threadsafe(shutdown.schedule, 128 + sig))
    else:
        for sig in (signal.SIGINT, signal.SIGTERM):
            loop.add_signal_handler(sig, shutdown.schedule, 128 + sig)
    try:
        if browser:
            await browser.start()
        server = create_server(browser, args.root)
        if args.check:
            await diagnose(browser)
        else:
            await serve(server)
    except BaseException:
        if shutdown.task:
            await shutdown.task
        elif browser:
            await browser.close()
        raise
    await shutdown.schedule(0)


def main():
    parser = argparse.ArgumentParser(prog="vibemol-mcp", description=__doc__)
    parser.add_argument("--check", action="store_true", help="Verify startup, report to stderr and exit")
    parser.add_argument("--url", default="https://vibemol.org/", help="VibeMol URL (default https://vibemol.org/)")
    parser.add_argument("--show", action="store_true", help="Show the isolated Chromium window")
    parser.add_argument("--viewport", type=viewport, default="1024x768", metavar="WxH", help="Page size (default 1024x768)")
    parser.add_argument("--channel", help="Playwright browser channel, for example chrome")
    parser.add_argument("--offline", action="store_true", help="Serve only the two Results tools")
    parser.add_argument("--root", action="append", metavar="DIR", help="Allowed file root (repeatable)")
    args = parser.parse_args()
    try:
        if not args.offline:
            url = urlsplit(args.url)
            if url.scheme not in {"http", "https"} or not url.hostname:
                raise ValueError("Expected an absolute http(s) URL")
        asyncio.run(run(args))
    except (KeyboardInterrupt, asyncio.CancelledError):
        return 0
    except Exception as exc:
        print(f"vibemol-mcp: {str(exc).splitlines()[0] if str(exc) else type(exc).__name__}. "
              "Use --offline to check Results files without Chromium.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
