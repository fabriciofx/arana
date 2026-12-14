# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio

from browserforge.fingerprints import FingerprintGenerator
from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer
from playwright.async_api import async_playwright

from arana.aio.engine import Chromium
from arana.aio.pages import FingerprintedPages
from tests.safe_port import SafePort


async def test_async_fingerprinted_pages_hide_the_headless_browser() -> None:
    server = Daemon(
        FakeHttpsServer(ContentGet("Who goes there?"), port=SafePort())
    )
    server.start()
    async with asyncio.timeout(60):
        playwright = await async_playwright().start()
        browser = await Chromium().browser(playwright, headless=True)
        page = await FingerprintedPages(browser).page(
            f"https://localhost:{server.port()}"
        )
        response = await page.open()
        agent = await response.html().evaluate("navigator.userAgent")
        await browser.close()
        await playwright.stop()
    server.stop()
    assert "Headless" not in agent, (
        f"FingerprintedPages revealed a headless browser as '{agent}'"
    )


async def test_async_fingerprinted_pages_use_the_given_fingerprints() -> None:
    server = Daemon(
        FakeHttpsServer(ContentGet("Who goes there?"), port=SafePort())
    )
    server.start()
    async with asyncio.timeout(60):
        playwright = await async_playwright().start()
        browser = await Chromium().browser(playwright, headless=True)
        page = await FingerprintedPages(
            browser, FingerprintGenerator(browser="firefox", os="linux")
        ).page(f"https://localhost:{server.port()}")
        response = await page.open()
        agent = await response.html().evaluate("navigator.userAgent")
        await browser.close()
        await playwright.stop()
    server.stop()
    assert "Firefox" in agent, (
        f"FingerprintedPages ignored the given fingerprints in '{agent}'"
    )
