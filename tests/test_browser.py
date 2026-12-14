# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import random
import re
from datetime import datetime, timedelta, timezone

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.browser import (
    AsyncBrowser,
    AsyncChromium,
    AsyncFirefox,
    AsyncLogged,
    AsyncWebkit,
    SyncChromium,
    SyncFirefox,
    SyncLogged,
    SyncWebkit,
)
from arana.console import FakeConsole


def test_chromium() -> None:
    browser = SyncChromium()
    browser.open()
    browser.close()


def test_firefox() -> None:
    browser = SyncFirefox()
    browser.open()
    browser.close()


def test_webkit() -> None:
    browser = SyncWebkit()
    browser.open()
    browser.close()


def test_logged() -> None:
    console = FakeConsole()
    browser = SyncLogged(SyncChromium(), console=console)
    browser.open()
    browser.close()
    assert re.search(
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Opening browser Chromium... "
        r"done.\n"
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Closing browser Chromium... "
        r"done.\n",
        console.stderr(),
    )


def test_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    browser = SyncLogged(SyncChromium(), hours, console)
    before = datetime.now(zone).strftime("%H")
    browser.open()
    browser.close()
    after = datetime.now(zone).strftime("%H")
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Logged browser ignored the {hours} hours timezone offset"
    )


async def status(browser: AsyncBrowser) -> int:
    server = Daemon(FakeHttpsServer(ContentGet("Olá, Aranha!")))
    server.start()
    async with asyncio.timeout(60):
        await browser.open()
        page = await browser.page(f"https://localhost:{server.port()}")
        response = await page.open()
        await browser.close()
    server.stop()
    return response.status()


async def test_async_chromium_opens_page() -> None:
    success_ok = 200
    assert await status(AsyncChromium()) == success_ok, (
        "AsyncChromium failed to open a served page"
    )


async def test_async_firefox_opens_page() -> None:
    success_ok = 200
    assert await status(AsyncFirefox()) == success_ok, (
        "AsyncFirefox failed to open a served page"
    )


async def test_async_webkit_opens_page() -> None:
    success_ok = 200
    assert await status(AsyncWebkit()) == success_ok, (
        "AsyncWebkit failed to open a served page"
    )


async def test_async_logged_logs_open_and_close() -> None:
    console = FakeConsole()
    browser = AsyncLogged(AsyncChromium(), console=console)
    async with asyncio.timeout(60):
        await browser.open()
        await browser.close()
    assert re.search(
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Opening browser Chromium... "
        r"done.\n"
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Closing browser Chromium... "
        r"done.\n",
        console.stderr(),
    ), "AsyncLogged browser did not log its opening and closing"


async def test_async_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    browser = AsyncLogged(AsyncChromium(), hours, console)
    before = datetime.now(zone).strftime("%H")
    async with asyncio.timeout(60):
        await browser.open()
        await browser.close()
    after = datetime.now(zone).strftime("%H")
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"AsyncLogged browser ignored the {hours} hours timezone offset"
    )
