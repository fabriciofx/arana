# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import itertools
import random
import re
import threading
from datetime import datetime, timedelta, timezone

from fake_https_server.request import ContentGet, Fail, FileContentGet
from fake_https_server.retries import SyncRetries
from fake_https_server.server import Daemon, FakeHttpsServer

import arana.browser
import arana.page
from arana.browser import AsyncChromium, SyncChromium
from arana.console import FakeConsole
from arana.rndm import AsyncRandomWait, SyncRandomWait


def test_url() -> None:
    url = "https://www.example.com"
    browser = SyncChromium()
    browser.open()
    page = browser.page(url)
    assert page.url() == url
    browser.close()


def test_not_open() -> None:
    browser = SyncChromium()
    browser.open()
    page = browser.page("https://www.example.com")
    page.close()
    browser.close()


def test_scroll() -> None:
    success_ok = 200
    server = Daemon(
        FakeHttpsServer(
            FileContentGet(
                "tests/contents/galpoes-depositos-armazens-alugar-sp.html"
            )
        )
    )
    browser = SyncChromium()
    browser.open()
    server.start()
    url = (
        f"https://localhost:{server.port()}/aluguel/galpao-deposito-armazem/sp/"
    )
    page = browser.page(url)
    response = page.open()
    done = page.scroll(SyncRandomWait(0, 0))
    assert response.status() == success_ok
    assert done
    page.close()
    browser.close()
    server.stop()


def test_logged() -> None:
    server = Daemon(
        FakeHttpsServer(
            FileContentGet("tests/contents/armazem-arpoador-sp.html"),
        )
    )
    console = FakeConsole()
    browser = SyncChromium()
    browser.open()
    server.start()
    port = server.port()
    url = (
        f"https://localhost:{port}/imovel/aluguel-galpao-deposito"
        f"-armazem-com-cozinha-jardim-arpoador-zona-oeste-zona-oeste"
        f"-sao-paulo-sp-250m2-id-2743779110/"
    )
    page = arana.page.SyncLogged(browser.page(url), console=console)
    page.open()
    page.close()
    browser.close()
    server.stop()
    assert re.search(
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Opening "
        f"'https://localhost:{port}/imovel/aluguel-galpao-deposito-armazem-com-"
        r"cozinha-jardim-arpoador-zona-oeste-zona-oeste-sao-paulo-sp-250m2-id-"
        r"2743779110/'... done.\n"
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Closing "
        f"'https://localhost:{port}/imovel/aluguel-galpao-deposito-armazem-com-"
        r"cozinha-jardim-arpoador-zona-oeste-zona-oeste-sao-paulo-sp-250m2-id-"
        r"2743779110/'... done.\n",
        console.stderr(),
    )


def test_retry() -> None:
    success_ok = 200
    retries = 1
    msg = "Retry Page Test!"
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet(msg),
                SyncRetries(retries, itertools.count(), threading.Lock()),
            )
        )
    )
    browser = SyncChromium()
    browser.open()
    server.start()
    url = f"https://localhost:{server.port()}/index.html"
    page = arana.page.SyncRetry(browser.page(url))
    response = page.open()
    assert response.status() == success_ok
    assert (
        response.html().content()
        == f"<html><head></head><body>{msg}</body></html>"
    )
    page.close()
    browser.close()
    server.stop()


def test_retry_logged() -> None:
    success_ok = 200
    retries = 1
    msg = "Retry Page Test!"
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet(msg),
                SyncRetries(retries, itertools.count(), threading.Lock()),
            )
        )
    )
    browser = arana.browser.SyncLogged(SyncChromium())
    browser.open()
    server.start()
    url = f"https://localhost:{server.port()}/index.html"
    page = arana.page.SyncRetry(browser.page(url))
    response = page.open()
    assert response.status() == success_ok
    assert (
        response.html().content()
        == f"<html><head></head><body>{msg}</body></html>"
    )
    page.close()
    browser.close()
    server.stop()


def test_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    browser = SyncChromium()
    browser.open()
    page = arana.page.SyncLogged(
        browser.page("https://www.example.com"), hours, console
    )
    before = datetime.now(zone).strftime("%H")
    page.close()
    after = datetime.now(zone).strftime("%H")
    browser.close()
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Logged page ignored the {hours} hours timezone offset"
    )


async def test_async_page_keeps_url() -> None:
    url = f"https://www.example.com/{random.randint(1, 99999)}"
    browser = AsyncChromium()
    async with asyncio.timeout(60):
        await browser.open()
        page = await browser.page(url)
        await browser.close()
    assert page.url() == url, "AsyncPwPage lost the url it was created with"


async def test_async_page_reads_element_text() -> None:
    msg = f"Aranha {random.randint(1, 99999)}"
    server = Daemon(FakeHttpsServer(ContentGet(f"<p id='spider'>{msg}</p>")))
    server.start()
    browser = AsyncChromium()
    async with asyncio.timeout(60):
        await browser.open()
        page = await browser.page(f"https://localhost:{server.port()}")
        response = await page.open()
        text = await response.html().element("#spider").text()
        await browser.close()
    server.stop()
    assert text == msg, "AsyncPwElement did not read the element text"


async def test_async_page_reads_element_attribute() -> None:
    link = f"/teia/{random.randint(1, 99999)}"
    server = Daemon(FakeHttpsServer(ContentGet(f"<a href='{link}'>teia</a>")))
    server.start()
    browser = AsyncChromium()
    async with asyncio.timeout(60):
        await browser.open()
        page = await browser.page(f"https://localhost:{server.port()}")
        response = await page.open()
        href = await response.html().by_role("link").attribute("href")
        await browser.close()
    server.stop()
    assert href == link, "AsyncPwElement did not read the element attribute"


async def test_async_page_scrolls() -> None:
    server = Daemon(
        FakeHttpsServer(
            FileContentGet(
                "tests/contents/galpoes-depositos-armazens-alugar-sp.html"
            )
        )
    )
    server.start()
    browser = AsyncChromium()
    async with asyncio.timeout(120):
        await browser.open()
        page = await browser.page(f"https://localhost:{server.port()}/")
        await page.open()
        done = await page.scroll(AsyncRandomWait(0, 0))
        await browser.close()
    server.stop()
    assert done, "AsyncPwPage did not finish scrolling"


async def test_async_logged_page_logs_open_and_close() -> None:
    server = Daemon(FakeHttpsServer(ContentGet("Teia")))
    server.start()
    console = FakeConsole()
    browser = AsyncChromium()
    url = f"https://localhost:{server.port()}/teia"
    async with asyncio.timeout(60):
        await browser.open()
        page = arana.page.AsyncLogged(await browser.page(url), console=console)
        await page.open()
        await page.close()
        await browser.close()
    server.stop()
    assert re.search(
        rf"\[[0-9:.]{{15}}] Opening '{url}'... done.\n"
        rf"\[[0-9:.]{{15}}] Closing '{url}'... done.\n",
        console.stderr(),
    ), "AsyncLogged page did not log its opening and closing"


async def test_async_retry_recovers_from_failures() -> None:
    msg = f"Retry {random.randint(1, 99999)}"
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet(msg),
                SyncRetries(
                    random.randint(1, 3), itertools.count(), threading.Lock()
                ),
            )
        )
    )
    server.start()
    browser = arana.browser.AsyncLogged(AsyncChromium(), console=FakeConsole())
    async with asyncio.timeout(90):
        await browser.open()
        page = arana.page.AsyncRetry(
            await browser.page(f"https://localhost:{server.port()}/"),
            AsyncRandomWait(1, 1),
            5,
        )
        response = await page.open()
        content = await response.html().content()
        await browser.close()
    server.stop()
    assert content == f"<html><head></head><body>{msg}</body></html>", (
        "AsyncRetry page did not recover after the server failures"
    )


async def test_async_retry_gives_up_after_max_retries() -> None:
    not_found = 404
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet("nunca"),
                SyncRetries(1000, itertools.count(), threading.Lock()),
            )
        )
    )
    server.start()
    browser = AsyncChromium()
    async with asyncio.timeout(60):
        await browser.open()
        page = arana.page.AsyncRetry(
            await browser.page(f"https://localhost:{server.port()}/"),
            AsyncRandomWait(0, 0),
            random.randint(1, 3),
        )
        response = await page.open()
        await browser.close()
    server.stop()
    assert response.status() == not_found, (
        "AsyncRetry page did not give up after its maximum retries"
    )


async def test_async_opens_pages_concurrently() -> None:
    total = random.randint(3, 8)
    success_ok = 200
    server = Daemon(FakeHttpsServer(ContentGet("Muitas aranhas")))
    server.start()
    browser = AsyncChromium()
    async with asyncio.timeout(120):
        await browser.open()
        pages = await asyncio.gather(
            *(
                browser.page(f"https://localhost:{server.port()}/{index}")
                for index in range(total)
            )
        )
        responses = await asyncio.gather(*(page.open() for page in pages))
        await browser.close()
    server.stop()
    assert [response.status() for response in responses] == [
        success_ok
    ] * total, f"AsyncChromium failed to open {total} pages concurrently"


async def test_async_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    browser = AsyncChromium()
    async with asyncio.timeout(60):
        await browser.open()
        page = arana.page.AsyncLogged(
            await browser.page("https://www.example.com"), hours, console
        )
        before = datetime.now(zone).strftime("%H")
        await page.close()
        after = datetime.now(zone).strftime("%H")
        await browser.close()
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"AsyncLogged page ignored the {hours} hours timezone offset"
    )
