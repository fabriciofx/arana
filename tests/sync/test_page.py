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

import arana.sync.browser
import arana.sync.page
from arana.console import FakeConsole
from arana.sync.browser import Chromium
from arana.sync.html import PlainHtml
from arana.sync.page import Page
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
    browser = Chromium()
    browser.open()
    page = browser.page(url)
    assert page.url() == url
    browser.close()


def test_not_open() -> None:
    browser = Chromium()
    browser.open()
    page = browser.page("https://www.example.com")
    page.close()
    browser.close()


def test_scroll() -> None:
    success_ok = 200
    server = Daemon(
        FakeHttpsServer(FileContentGet("tests/contents/large.html"))
    )
    browser = Chromium()
    browser.open()
    server.start()
    url = f"https://localhost:{server.port()}/warehouses/rent/"
    page = browser.page(url)
    response = page.open()
    done = page.scroll(RandomWait(0, 0))
    assert response.status() == success_ok
    assert done
    page.close()
    browser.close()
    server.stop()


def test_logged() -> None:
    server = Daemon(
        FakeHttpsServer(
            FileContentGet("tests/contents/large.html"),
        )
    )
    console = FakeConsole()
    browser = Chromium()
    browser.open()
    server.start()
    port = server.port()
    url = (
        f"https://localhost:{port}/property/warehouse-for-rent-with-kitchen"
        f"-and-garden-250m2-id-2743779110/"
    )
    page = arana.sync.page.Logged(browser.page(url), console=console)
    page.open()
    page.close()
    browser.close()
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
    browser = Chromium()
    browser.open()
    server.start()
    url = f"https://localhost:{server.port()}/index.html"
    page = arana.sync.page.Retry(browser.page(url))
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
    browser = arana.sync.browser.Logged(Chromium())
    browser.open()
    server.start()
    url = f"https://localhost:{server.port()}/index.html"
    page = arana.sync.page.Retry(browser.page(url))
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
    browser = Chromium()
    browser.open()
    page = arana.sync.page.Logged(
        browser.page("https://www.example.com"), hours, console
    )
    before = datetime.now(zone).strftime("%H")
    page.close()
    after = datetime.now(zone).strftime("%H")
    browser.close()
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Logged page ignored the {hours} hours timezone offset"
    )


def test_retry_recovers_without_waiting() -> None:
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
    browser = Chromium()
    browser.open()
    page = arana.sync.page.Retry(
        browser.page(f"https://localhost:{server.port()}/"),
        RandomWait(0, 0),
        5,
    )
    status = page.open().status()
    browser.close()
    server.stop()
    assert status == success_ok, "Retry page did not recover without waiting"


def test_retry_opens_again_until_it_succeeds() -> None:
    success_ok = 200
    failures = random.randint(1, 5)
    page = arana.sync.page.Retry(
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
        f"Retry page gave up before its {failures} retries were spent"
    )


def test_retry_gives_up_when_retries_run_out() -> None:
    not_found = 404
    failures = random.randint(2, 5)
    page = arana.sync.page.Retry(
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
        f"Retry page kept opening after its {failures - 1} retries"
    )
