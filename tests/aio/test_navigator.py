# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import random
import re

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.aio.engine import Chromium, Firefox, Webkit
from arana.aio.navigator import Async, Instrumented, Navigator
from arana.console import FakeConsole
from arana.timestamp import FakeTimestamp
from tests.safe_port import SafePort


async def status(navigator: Navigator) -> int:
    server = Daemon(
        FakeHttpsServer(ContentGet("Hello, Spider!"), port=SafePort())
    )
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


async def test_async_instrumented_writes_the_given_timestamp() -> None:
    stamp = (
        f"{random.randint(0, 23):02}:{random.randint(0, 59):02}:"
        f"{random.randint(0, 59):02}.{random.randint(0, 999999):06}"
    )
    console = FakeConsole()
    async with asyncio.timeout(60):
        session = await Instrumented(
            Async(Chromium()), FakeTimestamp(stamp), console
        ).session()
        await session.close()
    assert console.stderr().startswith(f"[{stamp}] "), (
        "Instrumented navigator did not write the timestamp it was given"
    )
