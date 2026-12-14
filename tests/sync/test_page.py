# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import itertools
import random
import re
import threading
from collections.abc import Iterator
from datetime import datetime, timedelta, timezone
from typing import final

from fake_https_server.request import ContentGet, Fail, FileContentGet
from fake_https_server.retries import SyncRetries
from fake_https_server.server import Daemon, FakeHttpsServer
from playwright.sync_api import sync_playwright

from arana.console import FakeConsole
from arana.sync.engine import Chromium
from arana.sync.html import PlainHtml
from arana.sync.navigator import Sync
from arana.sync.page import FingerprintedPages, Logged, Page, Retried
from arana.sync.response import PwResponse, Response
from arana.sync.rndm import RandomWait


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

    def open(self) -> Response:
        if next(self.__count) < self.__failures:
            msg = f"FlakyPage failed to open '{self.__url}'"
            raise ConnectionError(msg)
        return PwResponse(200, PlainHtml("<html></html>"), self.__url)

    def pause(self) -> None:
        pass

    def close(self) -> None:
        pass

    def reload(self) -> Response | None:
        return None

    def scroll(self, random_wait: RandomWait) -> bool:
        return True


def test_url() -> None:
    url = "https://www.example.com"
    session = Sync(Chromium()).session()
    page = session.page(url)
    assert page.url() == url
    session.close()


def test_not_open() -> None:
    session = Sync(Chromium()).session()
    page = session.page("https://www.example.com")
    page.close()
    session.close()


def test_fingerprinted_pages_hide_the_headless_browser() -> None:
    server = Daemon(FakeHttpsServer(ContentGet("Who goes there?")))
    server.start()
    playwright = sync_playwright().start()
    browser = Chromium().browser(playwright, headless=True)
    page = FingerprintedPages(browser).page(
        f"https://localhost:{server.port()}"
    )
    agent = page.open().html().evaluate("navigator.userAgent")
    browser.close()
    playwright.stop()
    server.stop()
    assert "Headless" not in agent, (
        f"FingerprintedPages revealed a headless browser as '{agent}'"
    )


def test_scroll() -> None:
    success_ok = 200
    server = Daemon(
        FakeHttpsServer(FileContentGet("tests/contents/large.html"))
    )
    session = Sync(Chromium()).session()
    server.start()
    url = f"https://localhost:{server.port()}/warehouses/rent/"
    page = session.page(url)
    response = page.open()
    done = page.scroll(RandomWait(0, 0))
    assert response.status() == success_ok
    assert done
    page.close()
    session.close()
    server.stop()


def test_logged() -> None:
    server = Daemon(
        FakeHttpsServer(
            FileContentGet("tests/contents/large.html"),
        )
    )
    console = FakeConsole()
    session = Sync(Chromium()).session()
    server.start()
    port = server.port()
    url = (
        f"https://localhost:{port}/property/warehouse-for-rent-with-kitchen"
        f"-and-garden-250m2-id-2743779110/"
    )
    page = Logged(session.page(url), console=console)
    page.open()
    page.close()
    session.close()
    server.stop()
    assert re.search(
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Opening "
        f"'https://localhost:{port}/property/warehouse-for-rent-with-kitchen-"
        r"and-garden-250m2-id-2743779110/'... done.\n"
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Closing "
        f"'https://localhost:{port}/property/warehouse-for-rent-with-kitchen-"
        r"and-garden-250m2-id-2743779110/'... done.\n",
        console.stderr(),
    )


def test_retried() -> None:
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
    session = Sync(Chromium()).session()
    server.start()
    url = f"https://localhost:{server.port()}/index.html"
    page = Retried(session.page(url))
    response = page.open()
    assert response.status() == success_ok
    assert (
        response.html().content()
        == f"<html><head></head><body>{msg}</body></html>"
    )
    page.close()
    session.close()
    server.stop()


def test_retried_logged() -> None:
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
    session = Sync(Chromium()).session()
    server.start()
    url = f"https://localhost:{server.port()}/index.html"
    page = Retried(Logged(session.page(url), console=FakeConsole()))
    response = page.open()
    assert response.status() == success_ok
    assert (
        response.html().content()
        == f"<html><head></head><body>{msg}</body></html>"
    )
    page.close()
    session.close()
    server.stop()


def test_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    session = Sync(Chromium()).session()
    page = Logged(session.page("https://www.example.com"), hours, console)
    before = datetime.now(zone).strftime("%H")
    page.close()
    after = datetime.now(zone).strftime("%H")
    session.close()
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Logged page ignored the {hours} hours timezone offset"
    )


def test_retried_recovers_without_waiting() -> None:
    success_ok = 200
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet("Hurry up"),
                SyncRetries(
                    random.randint(1, 3), itertools.count(), threading.Lock()
                ),
            )
        )
    )
    server.start()
    session = Sync(Chromium()).session()
    page = Retried(
        session.page(f"https://localhost:{server.port()}/"),
        RandomWait(0, 0),
        5,
    )
    status = page.open().status()
    session.close()
    server.stop()
    assert status == success_ok, "Retried page did not recover without waiting"


def test_retried_opens_again_until_it_succeeds() -> None:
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
    response = page.open()
    assert response.status() == success_ok, (
        f"Retried page gave up before its {failures} retries were spent"
    )


def test_retried_gives_up_when_retries_run_out() -> None:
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
    response = page.open()
    assert response.status() == not_found, (
        f"Retried page kept opening after its {failures - 1} retries"
    )
