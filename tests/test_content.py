# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import random
import re
from datetime import datetime, timedelta, timezone

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.browser import AsyncChromium, SyncChromium
from arana.console import FakeConsole
from arana.content import (
    AsyncContentText,
    AsyncLogged,
    AsyncRetry,
    SyncContentText,
    SyncLogged,
)
from arana.response import AsyncNotFoundResponse
from arana.rndm import AsyncRandomWait


def test_refine() -> None:
    success_ok = 200
    text = "It works!"
    browser = SyncChromium()
    browser.open()
    server = Daemon(FakeHttpsServer(ContentGet(text)))
    server.start()
    url = f"https://localhost:{server.port()}"
    page = browser.page(url)
    response = page.open()
    result = SyncContentText(url).refine(response)
    assert response.status() == success_ok
    assert result["text"] == text
    page.close()
    server.stop()
    browser.close()


def test_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    browser = SyncChromium()
    browser.open()
    server = Daemon(FakeHttpsServer(ContentGet("Zé Grilo")))
    server.start()
    url = f"https://localhost:{server.port()}"
    page = browser.page(url)
    response = page.open()
    before = datetime.now(zone).strftime("%H")
    SyncLogged(SyncContentText(url), hours, console).refine(response)
    after = datetime.now(zone).strftime("%H")
    page.close()
    server.stop()
    browser.close()
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Logged content ignored the {hours} hours timezone offset"
    )


async def test_async_refine_reads_body_text() -> None:
    text = f"Funciona {random.randint(1, 99999)}!"
    server = Daemon(FakeHttpsServer(ContentGet(text)))
    server.start()
    url = f"https://localhost:{server.port()}"
    browser = AsyncChromium()
    async with asyncio.timeout(60):
        await browser.open()
        page = await browser.page(url)
        result = await AsyncContentText(url).refine(await page.open())
        await browser.close()
    server.stop()
    assert result["text"] == text, "AsyncContentText did not read the body text"


async def test_async_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    server = Daemon(FakeHttpsServer(ContentGet("Zé Grilo")))
    server.start()
    url = f"https://localhost:{server.port()}"
    browser = AsyncChromium()
    async with asyncio.timeout(60):
        await browser.open()
        page = await browser.page(url)
        response = await page.open()
        before = datetime.now(zone).strftime("%H")
        await AsyncLogged(AsyncContentText(url), hours, console).refine(
            response
        )
        after = datetime.now(zone).strftime("%H")
        await browser.close()
    server.stop()
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"AsyncLogged content ignored the {hours} hours timezone offset"
    )


async def test_async_retry_refines_again_from_a_new_page() -> None:
    text = f"De novo {random.randint(1, 99999)}"
    server = Daemon(FakeHttpsServer(ContentGet(text)))
    server.start()
    url = f"https://localhost:{server.port()}"
    browser = AsyncChromium()
    async with asyncio.timeout(60):
        await browser.open()
        result = await AsyncRetry(
            AsyncContentText(url), browser, AsyncRandomWait(0, 0), 3
        ).refine(AsyncNotFoundResponse(url))
        await browser.close()
    server.stop()
    assert result["text"] == text, (
        "AsyncRetry content did not refine again from a fresh page"
    )
