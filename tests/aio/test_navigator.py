# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import random
import re
from datetime import datetime, timedelta, timezone

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.aio.engine import Chromium, Firefox, Webkit
from arana.aio.navigator import Async, Instrumented, Navigator
from arana.console import FakeConsole


async def status(navigator: Navigator) -> int:
    server = Daemon(FakeHttpsServer(ContentGet("Hello, Spider!")))
    server.start()
    async with asyncio.timeout(60):
        session = await navigator.session()
        page = await session.page(f"https://localhost:{server.port()}")
        response = await page.open()
        await session.close()
    server.stop()
    return response.status()


async def test_async_chromium_opens_page() -> None:
    success_ok = 200
    assert await status(Async(Chromium())) == success_ok, (
        "Chromium failed to open a served page"
    )


async def test_async_firefox_opens_page() -> None:
    success_ok = 200
    assert await status(Async(Firefox())) == success_ok, (
        "Firefox failed to open a served page"
    )


async def test_async_webkit_opens_page() -> None:
    success_ok = 200
    assert await status(Async(Webkit())) == success_ok, (
        "Webkit failed to open a served page"
    )


async def test_async_instrumented_logs_opening_and_closing_the_browser() -> (
    None
):
    console = FakeConsole()
    async with asyncio.timeout(60):
        session = await Instrumented(
            Async(Chromium()), console=console
        ).session()
        await session.close()
    assert re.search(
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Opening browser Chromium... "
        r"done.\n"
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Closing browser Chromium... "
        r"done.\n",
        console.stderr(),
    ), "Instrumented navigator did not log its opening and closing"


async def test_async_instrumented_uses_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    before = datetime.now(zone).strftime("%H")
    async with asyncio.timeout(60):
        session = await Instrumented(
            Async(Chromium()), hours, console
        ).session()
        await session.close()
    after = datetime.now(zone).strftime("%H")
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Instrumented navigator ignored the {hours} hours timezone offset"
    )
