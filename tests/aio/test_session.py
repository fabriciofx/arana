# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import random
import re

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer
from playwright.async_api import async_playwright

from arana.aio.engine import Chromium
from arana.aio.session import PwSession, Traced
from arana.console import FakeConsole


async def test_async_session_closes_its_browser() -> None:
    async with asyncio.timeout(60):
        playwright = await async_playwright().start()
        browser = await Chromium().browser(playwright, headless=True)
        await PwSession(playwright, browser).close()
    assert not browser.is_connected(), "PwSession left its browser connected"


async def test_async_session_opens_served_page() -> None:
    success_ok = 200
    server = Daemon(FakeHttpsServer(ContentGet("Hello, Session!")))
    server.start()
    async with asyncio.timeout(60):
        playwright = await async_playwright().start()
        session = PwSession(
            playwright, await Chromium().browser(playwright, headless=True)
        )
        page = await session.page(f"https://localhost:{server.port()}")
        status = (await page.open()).status()
        await session.close()
    server.stop()
    assert status == success_ok, "PwSession failed to open a served page"


async def test_async_traced_logs_pages_and_closing() -> None:
    console = FakeConsole()
    url = f"https://www.example.com/{random.randint(1, 99999)}"
    async with asyncio.timeout(60):
        playwright = await async_playwright().start()
        session = Traced(
            PwSession(
                playwright, await Chromium().browser(playwright, headless=True)
            ),
            "Chromium",
            console=console,
        )
        await (await session.page(url)).close()
        await session.close()
    assert re.fullmatch(
        rf"\[[0-9:.]{{15}}] Creating a new page... done.\n"
        rf"\[[0-9:.]{{15}}] Closing '{url}'... done.\n"
        rf"\[[0-9:.]{{15}}] Closing browser Chromium... done.\n",
        console.stderr(),
    ), "Traced session did not log its pages and closing"
