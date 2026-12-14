# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import random
import re
from datetime import datetime, timedelta, timezone

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.aio.browser import Chromium
from arana.aio.content import ContentText, Logged, Retry
from arana.aio.response import NotFoundResponse
from arana.aio.rndm import RandomWait
from arana.console import FakeConsole


async def test_async_refine_reads_body_text() -> None:
    text = f"It works {random.randint(1, 99999)}!"
    server = Daemon(FakeHttpsServer(ContentGet(text)))
    server.start()
    url = f"https://localhost:{server.port()}"
    browser = Chromium()
    async with asyncio.timeout(60):
        await browser.open()
        page = await browser.page(url)
        result = await ContentText(url).refine(await page.open())
        await browser.close()
    server.stop()
    assert result["text"] == text, "ContentText did not read the body text"


async def test_async_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    server = Daemon(FakeHttpsServer(ContentGet("Jiminy Cricket")))
    server.start()
    url = f"https://localhost:{server.port()}"
    browser = Chromium()
    async with asyncio.timeout(60):
        await browser.open()
        page = await browser.page(url)
        response = await page.open()
        before = datetime.now(zone).strftime("%H")
        await Logged(ContentText(url), hours, console).refine(response)
        after = datetime.now(zone).strftime("%H")
        await browser.close()
    server.stop()
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Logged content ignored the {hours} hours timezone offset"
    )


async def test_async_retry_refines_again_from_a_new_page() -> None:
    text = f"Once again {random.randint(1, 99999)}"
    server = Daemon(FakeHttpsServer(ContentGet(text)))
    server.start()
    url = f"https://localhost:{server.port()}"
    browser = Chromium()
    async with asyncio.timeout(60):
        await browser.open()
        result = await Retry(
            ContentText(url), browser, RandomWait(0, 0), 3
        ).refine(NotFoundResponse(url))
        await browser.close()
    server.stop()
    assert result["text"] == text, (
        "Retry content did not refine again from a fresh page"
    )
