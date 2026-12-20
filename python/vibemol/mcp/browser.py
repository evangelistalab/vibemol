"""One private Playwright workspace. Only the public registry runs commands."""

import asyncio
import logging
from tempfile import TemporaryDirectory
from urllib.parse import urlsplit

from playwright.async_api import Error as PlaywrightError, async_playwright

LOG = logging.getLogger(__name__)
COMMAND_VERSION = 1
CALL_TIMEOUT = 60
ANALYTICS = ("googletagmanager.com", "google-analytics.com")


async def filter_requests(route):
    host = (urlsplit(route.request.url).hostname or "").rstrip(".")
    if any(host == domain or host.endswith("." + domain) for domain in ANALYTICS):
        await route.abort()
    else:
        await route.continue_()


class Browser:
    def __init__(self, url, viewport, *, show=False, channel=None):
        self.url = url
        self.viewport = viewport
        self.show = show
        self.channel = channel
        self.context = self.page = self._playwright = self._profile = None
        self.dialog = None
        self.reset = False
        self._crashed = False

    async def start(self):
        self._playwright = await async_playwright().start()
        await self._open()

    async def _close_context(self):
        # Closing a persistent context closes its entire browser.
        if self.context:
            await asyncio.wait_for(self.context.close(), 5)

    async def close(self):
        try:
            try:
                await self._close_context()
            finally:
                if self._playwright:
                    await asyncio.wait_for(self._playwright.stop(), 5)
        finally:
            if self._profile:
                self._profile.cleanup()

    async def _dismiss(self, dialog):
        self.dialog = {"type": dialog.type, "message": dialog.message}
        await dialog.dismiss()

    def _crash(self, page):
        if page is self.page:
            self._crashed = True

    async def _open(self):
        if self._profile:
            await self._close_context()
            self._profile.cleanup()
        self._crashed = False
        self._profile = TemporaryDirectory(prefix="vibemol-mcp-")
        try:
            self.context = await self._playwright.chromium.launch_persistent_context(
                self._profile.name, headless=not self.show, channel=self.channel,
                handle_sigint=False, handle_sigterm=False, service_workers="block",
                viewport={"width": self.viewport[0], "height": self.viewport[1]},
                args=["--use-angle=swiftshader", "--enable-unsafe-swiftshader"] if not self.show else [],
            )
        except PlaywrightError as exc:
            raise RuntimeError(
                "Cannot launch Chromium. Run python -m playwright install chromium "
                "or use --channel chrome for an installed browser. " + str(exc).splitlines()[0]
            ) from exc
        await self.context.route("**/*", filter_requests)
        self.page = self.context.pages[0] if self.context.pages else await self.context.new_page()
        self.page.on("crash", self._crash)
        self.page.on("dialog", self._dismiss)
        self.page.on("console", lambda m: LOG.debug("Browser %s: %s", m.type, m.text))
        async with asyncio.timeout(CALL_TIMEOUT):
            response = await self.page.goto(self.url, wait_until="domcontentloaded")
            if response and not response.ok:
                raise RuntimeError(f"Cannot load {self.url} (HTTP {response.status})")
            await self.page.wait_for_function("() => window.VibeMolCommands?.list().length > 0")
            await self.page.evaluate("""async () => {
                let timer;
                try {
                    await Promise.race([window.VibeMolFragments?.ready?.(),
                        new Promise(resolve => { timer = setTimeout(resolve, 10000) })]);
                } finally { clearTimeout(timer); }
            }""")
            reply = await self._run("app.info", {})
            self.info = reply.get("value", {})
            version = self.info.get("commandVersion")
            if type(version) is not int or version != COMMAND_VERSION:
                raise RuntimeError(
                    f"Page commandVersion {version!r} is incompatible with server commandVersion {COMMAND_VERSION}"
                )
            self.commands = await self.page.evaluate("() => window.VibeMolCommands.list()")

    async def _run(self, command, arguments):
        return await self.page.evaluate(
            "([id, args]) => window.VibeMolCommands.run(id, args)", [command, arguments]
        )

    async def run(self, command, arguments):
        # Recover before dispatch only. Replaying a command could commit a write twice.
        if self._crashed or self.page.is_closed() or not self.context.browser.is_connected():
            self.reset = True
            await self._open()
        try:
            async with asyncio.timeout(CALL_TIMEOUT):
                return await self._run(command, arguments)
        except (TimeoutError, asyncio.CancelledError) as exc:
            # A timed-out in-page promise may still be running. Retire its workspace.
            self._crashed = True
            if isinstance(exc, TimeoutError):
                raise RuntimeError(f"{command} did not finish in {CALL_TIMEOUT} seconds") from exc
            raise
