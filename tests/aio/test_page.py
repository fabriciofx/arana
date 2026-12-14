# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import itertools
import random
import re
import threading
from collections.abc import Iterator
from typing import final

from fake_https_server.request import ContentGet, Fail, FileContentGet
from fake_https_server.retries import SyncRetries
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.aio.engine import Chromium
from arana.aio.html import PlainHtml
from arana.aio.navigator import Async
from arana.aio.page import Logged, Page, Retried
from arana.aio.response import PlaywrightResponse, Response
from arana.aio.wait import RandomWait
from arana.console import FakeConsole
from arana.timestamp import FakeTimestamp
from tests.safe_port import SafePort


@final
class FlakyPage(Page):
    """Page that fails to open a given number of times.

    +------------------------------------------------------------+
    | A page whose first openings fail, numbered by an injected  |
    | counter, before it finally answers with a 200 response.    |
    +------------------------------------------------------------+
    """

    def __init__(self, url: str, failures: int, count: Iterator[int]) -> None:
        self.__url = url
        self.__failures = failures
        self.__count = count

    def url(self) -> str:
        return self.__url

    async def open(self) -> Response:
        if next(self.__count) < self.__failures:
            msg = f"FlakyPage failed to open '{self.__url}'"
            raise ConnectionError(msg)
        return PlaywrightResponse(200, PlainHtml("<html></html>"), self.__url)

    async def pause(self) -> None:
        pass

    async def close(self) -> None:
        pass

    async def reload(self) -> Response | None:
        return None

    async def scroll(self, random_wait: RandomWait) -> bool:
        return True


async def test_async_page_keeps_url() -> None:
    url = f"https://www.example.com/{random.randint(1, 99999)}"
    async with asyncio.timeout(60):
        session = await Async(Chromium()).session()
        page = await session.page(url)
        await session.close()
    assert page.url() == url, "PlaywrightPage lost the url it was created with"


async def test_async_page_closes_without_being_opened() -> None:
    async with asyncio.timeout(60):
        session = await Async(Chromium()).session()
        page = await session.page("https://www.example.com")
        await page.close()
        await session.close()


async def test_async_page_reads_element_text() -> None:
    msg = f"Spider {random.randint(1, 99999)}"
    server = Daemon(
        FakeHttpsServer(
            ContentGet(f"<p id='spider'>{msg}</p>"), port=SafePort()
        )
    )
    server.start()
    async with asyncio.timeout(60):
        session = await Async(Chromium()).session()
        page = await session.page(f"https://localhost:{server.port()}")
        response = await page.open()
        text = await response.html().element("#spider").text()
        await session.close()
    server.stop()
    assert text == msg, "PlaywrightElement did not read the element text"


async def test_async_page_reads_element_attribute() -> None:
    link = f"/web/{random.randint(1, 99999)}"
    server = Daemon(
        FakeHttpsServer(
            ContentGet(f"<a href='{link}'>web</a>"), port=SafePort()
        )
    )
    server.start()
    async with asyncio.timeout(60):
        session = await Async(Chromium()).session()
        page = await session.page(f"https://localhost:{server.port()}")
        response = await page.open()
        href = await response.html().by_role("link").attribute("href")
        await session.close()
    server.stop()
    assert href == link, "PlaywrightElement did not read the element attribute"


async def test_async_page_finishes_scrolling() -> None:
    server = Daemon(
        FakeHttpsServer(
            FileContentGet("tests/contents/large.html"), port=SafePort()
        )
    )
    server.start()
    async with asyncio.timeout(120):
        session = await Async(Chromium()).session()
        page = await session.page(f"https://localhost:{server.port()}/")
        await page.open()
        done = await page.scroll(RandomWait(0, 0))
        await session.close()
    server.stop()
    assert done, "PlaywrightPage did not finish scrolling"


async def test_async_logged_page_logs_opening_and_closing() -> None:
    server = Daemon(FakeHttpsServer(ContentGet("Web"), port=SafePort()))
    server.start()
    console = FakeConsole()
    url = f"https://localhost:{server.port()}/web"
    async with asyncio.timeout(60):
        session = await Async(Chromium()).session()
        page = Logged(await session.page(url), console=console)
        await page.open()
        await page.close()
        await session.close()
    server.stop()
    assert re.search(
        rf"\[[0-9:.]{{15}}] Opening '{url}'... done.\n"
        rf"\[[0-9:.]{{15}}] Closing '{url}'... done.\n",
        console.stderr(),
    ), "Logged page did not log its opening and closing"


async def test_async_retried_recovers_without_waiting() -> None:
    msg = f"Retry {random.randint(1, 99999)}"
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet(msg),
                SyncRetries(
                    random.randint(1, 3), itertools.count(), threading.Lock()
                ),
            ),
            port=SafePort(),
        )
    )
    server.start()
    async with asyncio.timeout(90):
        session = await Async(Chromium()).session()
        page = Retried(
            Logged(
                await session.page(f"https://localhost:{server.port()}/"),
                console=FakeConsole(),
            ),
            RandomWait(0, 0),
            5,
        )
        response = await page.open()
        content = await response.html().content()
        await session.close()
    server.stop()
    assert content == f"<html><head></head><body>{msg}</body></html>", (
        "Retried page did not recover after the server failures"
    )


async def test_async_retried_gives_up_when_the_server_keeps_failing() -> None:
    not_found = 404
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet("never"),
                SyncRetries(1000, itertools.count(), threading.Lock()),
            ),
            port=SafePort(),
        )
    )
    server.start()
    async with asyncio.timeout(60):
        session = await Async(Chromium()).session()
        page = Retried(
            await session.page(f"https://localhost:{server.port()}/"),
            RandomWait(0, 0),
            random.randint(1, 3),
        )
        response = await page.open()
        await session.close()
    server.stop()
    assert response.status() == not_found, (
        "Retried page did not give up after its maximum retries"
    )


async def test_async_session_opens_pages_concurrently() -> None:
    total = random.randint(3, 8)
    success_ok = 200
    server = Daemon(
        FakeHttpsServer(ContentGet("Many spiders"), port=SafePort())
    )
    server.start()
    async with asyncio.timeout(120):
        session = await Async(Chromium()).session()
        pages = await asyncio.gather(
            *(
                session.page(f"https://localhost:{server.port()}/{index}")
                for index in range(total)
            )
        )
        responses = await asyncio.gather(*(page.open() for page in pages))
        await session.close()
    server.stop()
    assert [response.status() for response in responses] == [
        success_ok
    ] * total, f"Chromium failed to open {total} pages concurrently"


async def test_async_logged_page_writes_the_given_timestamp() -> None:
    stamp = (
        f"{random.randint(0, 23):02}:{random.randint(0, 59):02}:"
        f"{random.randint(0, 59):02}.{random.randint(0, 999999):06}"
    )
    console = FakeConsole()
    async with asyncio.timeout(60):
        session = await Async(Chromium()).session()
        page = Logged(
            await session.page("https://www.example.com"),
            FakeTimestamp(stamp),
            console,
        )
        await page.close()
        await session.close()
    assert console.stderr().startswith(f"[{stamp}] "), (
        "Logged page did not write the timestamp it was given"
    )


async def test_async_retried_opens_again_until_it_succeeds() -> None:
    success_ok = 200
    failures = random.randint(1, 5)
    page = Retried(
        FlakyPage(
            f"https://localhost/{random.randint(1, 99999)}",
            failures,
            itertools.count(),
        ),
        RandomWait(0, 0),
        failures,
    )
    response = await page.open()
    assert response.status() == success_ok, (
        f"Retried page gave up before its {failures} retries were spent"
    )


async def test_async_retried_page_gives_up_when_retries_run_out() -> None:
    not_found = 404
    failures = random.randint(2, 5)
    page = Retried(
        FlakyPage(
            f"https://localhost/{random.randint(1, 99999)}",
            failures,
            itertools.count(),
        ),
        RandomWait(0, 0),
        failures - 1,
    )
    response = await page.open()
    assert response.status() == not_found, (
        f"Retried page kept opening after its {failures - 1} retries"
    )
