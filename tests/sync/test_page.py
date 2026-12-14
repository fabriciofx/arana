# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import itertools
import random
import re
import threading
from collections.abc import Iterator
from typing import final

from fake_https_server.request import ContentGet, Fail, FileContentGet
from fake_https_server.retries import SyncRetries
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.console import FakeConsole
from arana.sync.engine import Chromium
from arana.sync.html import PlainHtml
from arana.sync.navigator import Sync
from arana.sync.page import Logged, Page, Retried
from arana.sync.response import PlaywrightResponse, Response
from arana.sync.wait import RandomWait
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

    def open(self) -> Response:
        if next(self.__count) < self.__failures:
            msg = f"FlakyPage failed to open '{self.__url}'"
            raise ConnectionError(msg)
        return PlaywrightResponse(200, PlainHtml("<html></html>"), self.__url)

    def pause(self) -> None:
        pass

    def close(self) -> None:
        pass

    def reload(self) -> Response | None:
        return None

    def scroll(self, random_wait: RandomWait) -> bool:
        return True


def test_page_keeps_url() -> None:
    url = "https://www.example.com"
    session = Sync(Chromium()).session()
    page = session.page(url)
    assert page.url() == url
    session.close()


def test_page_closes_without_being_opened() -> None:
    session = Sync(Chromium()).session()
    page = session.page("https://www.example.com")
    page.close()
    session.close()


def test_page_finishes_scrolling() -> None:
    success_ok = 200
    server = Daemon(
        FakeHttpsServer(
            FileContentGet("tests/contents/large.html"), port=SafePort()
        )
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


def test_logged_page_logs_opening_and_closing() -> None:
    server = Daemon(
        FakeHttpsServer(
            FileContentGet("tests/contents/large.html"), port=SafePort()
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


def test_retried_page_recovers_from_a_server_failure() -> None:
    success_ok = 200
    retries = 1
    msg = "Retry Page Test!"
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet(msg),
                SyncRetries(retries, itertools.count(), threading.Lock()),
            ),
            port=SafePort(),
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


def test_retried_recovers_a_logged_page() -> None:
    success_ok = 200
    retries = 1
    msg = "Retry Page Test!"
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet(msg),
                SyncRetries(retries, itertools.count(), threading.Lock()),
            ),
            port=SafePort(),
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


def test_logged_page_writes_the_given_timestamp() -> None:
    stamp = (
        f"{random.randint(0, 23):02}:{random.randint(0, 59):02}:"
        f"{random.randint(0, 59):02}.{random.randint(0, 999999):06}"
    )
    console = FakeConsole()
    session = Sync(Chromium()).session()
    page = Logged(
        session.page("https://www.example.com"), FakeTimestamp(stamp), console
    )
    page.close()
    session.close()
    assert console.stderr().startswith(f"[{stamp}] "), (
        "Logged page did not write the timestamp it was given"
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
            ),
            port=SafePort(),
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


def test_retried_page_gives_up_when_retries_run_out() -> None:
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
