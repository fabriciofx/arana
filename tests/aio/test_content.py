# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import itertools
import random
import re
import threading
from datetime import datetime, timedelta, timezone
from http.server import BaseHTTPRequestHandler
from typing import Any, final

from fake_https_server.request import ContentGet, Request
from fake_https_server.retries import Retries, SyncRetries
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.aio.content import Content, ContentText, Logged, Retried
from arana.aio.engine import Chromium
from arana.aio.html import PlainHtml
from arana.aio.navigator import Async, Navigator
from arana.aio.page import Page
from arana.aio.response import NotFoundResponse, PwResponse, Response
from arana.aio.rndm import RandomWait
from arana.console import FakeConsole


@final
class Unavailable(Request):
    """Request answered as unavailable a given number of times.

    +-------------------------------------------------------------+
    | Answers 503 Service Unavailable while its retries last, and |
    | then hands the request over to the request it wraps.        |
    +-------------------------------------------------------------+
    """

    def __init__(self, request: Request, retries: Retries) -> None:
        self.__origin = request
        self.__retries = retries

    def action(self, handler: BaseHTTPRequestHandler) -> None:
        if self.__retries.consume():
            handler.send_response(503)
            handler.end_headers()
        else:
            self.__origin.action(handler)


@final
class TrackedPage(Page):
    """Page that reports its closing.

    +-------------------------------------------------------+
    | A page that always answers 200 and writes its url to  |
    | a shared list when it is closed.                      |
    +-------------------------------------------------------+
    """

    def __init__(self, url: str, closed: list[str]) -> None:
        self.__url = url
        self.__closed = closed

    def url(self) -> str:
        return self.__url

    async def open(self) -> Response:
        return PwResponse(200, PlainHtml("<html></html>"), self.__url)

    async def pause(self) -> None:
        pass

    async def close(self) -> None:
        self.__closed.append(self.__url)

    async def reload(self) -> Response | None:
        return None

    async def scroll(self, random_wait: RandomWait) -> bool:
        return True


@final
class TrackedNavigator(Navigator):
    """Browser that tracks the pages it creates.

    +----------------------------------------------------------+
    | Hands out pages that report their closing, writing each  |
    | created url to one shared list and each closed url to    |
    | another.                                                 |
    +----------------------------------------------------------+
    """

    def __init__(self, created: list[str], closed: list[str]) -> None:
        self.__created = created
        self.__closed = closed

    async def open(self, *, headless: bool = True) -> None:
        pass

    async def close(self) -> None:
        pass

    def name(self) -> str:
        return "Tracked"

    async def page(self, url: str) -> Page:
        self.__created.append(url)
        return TrackedPage(url, self.__closed)


@final
class BrokenContent(Content):
    """Content that can never be refined.

    +-------------------------------------------------------+
    | Fails every refining, as a scraper whose selectors no |
    | longer match the page.                                |
    +-------------------------------------------------------+
    """

    def __init__(self, url: str) -> None:
        self.__url = url

    def url(self) -> str:
        return self.__url

    async def refine(self, response: Response) -> dict[str, Any]:
        msg = f"BrokenContent cannot refine '{self.__url}'"
        raise ValueError(msg)


async def test_async_refine_reads_body_text() -> None:
    text = f"It works {random.randint(1, 99999)}!"
    server = Daemon(FakeHttpsServer(ContentGet(text)))
    server.start()
    url = f"https://localhost:{server.port()}"
    browser = Async(Chromium())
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
    browser = Async(Chromium())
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


async def test_async_retried_refines_again_from_a_new_page() -> None:
    text = f"Once again {random.randint(1, 99999)}"
    server = Daemon(FakeHttpsServer(ContentGet(text)))
    server.start()
    url = f"https://localhost:{server.port()}"
    browser = Async(Chromium())
    async with asyncio.timeout(60):
        await browser.open()
        result = await Retried(
            ContentText(url), browser, RandomWait(0, 0), 3
        ).refine(NotFoundResponse(url))
        await browser.close()
    server.stop()
    assert result["text"] == text, (
        "Retried content did not refine again from a fresh page"
    )


async def test_async_retried_refines_again_after_unavailable_answers() -> None:
    text = f"Back online {random.randint(1, 99999)}"
    server = Daemon(
        FakeHttpsServer(
            Unavailable(
                ContentGet(text),
                SyncRetries(
                    random.randint(1, 3), itertools.count(), threading.Lock()
                ),
            )
        )
    )
    server.start()
    url = f"https://localhost:{server.port()}"
    browser = Async(Chromium())
    async with asyncio.timeout(60):
        await browser.open()
        result = await Retried(
            ContentText(url), browser, RandomWait(0, 0), 5
        ).refine(NotFoundResponse(url))
        await browser.close()
    server.stop()
    assert result.get("text") == text, (
        "Retried content gave up after an unavailable answer"
    )


async def test_async_retried_gives_up_when_retries_run_out() -> None:
    retries = random.randint(1, 3)
    server = Daemon(
        FakeHttpsServer(
            Unavailable(
                ContentGet("Never served"),
                SyncRetries(retries + 1, itertools.count(), threading.Lock()),
            )
        )
    )
    server.start()
    url = f"https://localhost:{server.port()}"
    browser = Async(Chromium())
    async with asyncio.timeout(60):
        await browser.open()
        result = await Retried(
            ContentText(url), browser, RandomWait(0, 0), retries
        ).refine(NotFoundResponse(url))
        await browser.close()
    server.stop()
    assert result == {}, (
        f"Retried content kept refining after its {retries} retries"
    )


async def test_async_retried_closes_every_page_it_opens() -> None:
    url = f"https://localhost/{random.randint(1, 99999)}"
    created: list[str] = []
    closed: list[str] = []
    await Retried(
        BrokenContent(url),
        TrackedNavigator(created, closed),
        RandomWait(0, 0),
        random.randint(1, 5),
    ).refine(NotFoundResponse(url))
    assert closed == created, (
        f"Retried content left {len(created) - len(closed)} pages open"
    )
