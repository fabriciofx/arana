# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio

from playwright.async_api import async_playwright

from arana.aio.engine import Chromium, Engine, Firefox, Webkit


async def kind(engine: Engine) -> str:
    async with asyncio.timeout(60):
        playwright = await async_playwright().start()
        browser = await engine.browser(playwright, headless=True)
        name = browser.browser_type.name
        await browser.close()
        await playwright.stop()
    return name


async def test_async_chromium_launches_chromium() -> None:
    assert await kind(Chromium()) == "chromium", (
        "Chromium engine launched a browser other than chromium"
    )


async def test_async_firefox_launches_firefox() -> None:
    assert await kind(Firefox()) == "firefox", (
        "Firefox engine launched a browser other than firefox"
    )


async def test_async_webkit_launches_webkit() -> None:
    assert await kind(Webkit()) == "webkit", (
        "Webkit engine launched a browser other than webkit"
    )
