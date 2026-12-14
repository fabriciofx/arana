# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
import re
from typing import final

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer
from playwright.sync_api import sync_playwright

from arana.console import FakeConsole
from arana.sync.engine import Chromium
from arana.sync.page import Page
from arana.sync.pages import FingerprintedPages, Pages
from arana.sync.response import NotFoundResponse, Response
from arana.sync.session import PlaywrightSession, Traced
from arana.sync.wait import RandomWait
from tests.safe_port import SafePort


@final
class IdlePage(Page):
    """Page that does nothing.

    +-------------------------------------------------------+
    | A page bound to an url that answers 404 when opened   |
    | and ignores every other action, standing for any page |
    | a session may hand out.                               |
    +-------------------------------------------------------+
    """

    def __init__(self, url: str) -> None:
        self.__url = url

    def url(self) -> str:
        return self.__url

    def open(self) -> Response:
        return NotFoundResponse(self.__url)

    def pause(self) -> None:
        pass

    def close(self) -> None:
        pass

    def reload(self) -> Response | None:
        return None

    def scroll(self, random_wait: RandomWait) -> bool:
        return True


@final
class CannedPages(Pages):
    """Pages that always hand out the same page.

    +-----------------------------------------------------+
    | Answers every request for a new page with one page  |
    | given beforehand, whatever the url asked for.       |
    +-----------------------------------------------------+
    """

    def __init__(self, page: Page) -> None:
        self.__page = page

    def page(self, url: str) -> Page:
        return self.__page


def test_session_closes_its_browser() -> None:
    playwright = sync_playwright().start()
    browser = Chromium().browser(playwright, headless=True)
    PlaywrightSession(playwright, browser, FingerprintedPages(browser)).close()
    assert not browser.is_connected(), (
        "PlaywrightSession left its browser connected"
    )


def test_session_opens_served_page() -> None:
    success_ok = 200
    server = Daemon(
        FakeHttpsServer(ContentGet("Hello, Session!"), port=SafePort())
    )
    server.start()
    playwright = sync_playwright().start()
    browser = Chromium().browser(playwright, headless=True)
    session = PlaywrightSession(
        playwright, browser, FingerprintedPages(browser)
    )
    status = session.page(f"https://localhost:{server.port()}").open().status()
    session.close()
    server.stop()
    assert status == success_ok, (
        "PlaywrightSession failed to open a served page"
    )


def test_traced_logs_pages_and_closing() -> None:
    console = FakeConsole()
    url = f"https://www.example.com/{random.randint(1, 99999)}"
    playwright = sync_playwright().start()
    browser = Chromium().browser(playwright, headless=True)
    session = Traced(
        PlaywrightSession(playwright, browser, FingerprintedPages(browser)),
        "Chromium",
        console=console,
    )
    session.page(url).close()
    session.close()
    assert re.fullmatch(
        rf"\[[0-9:.]{{15}}] Creating a new page... done.\n"
        rf"\[[0-9:.]{{15}}] Closing '{url}'... done.\n"
        rf"\[[0-9:.]{{15}}] Closing browser Chromium... done.\n",
        console.stderr(),
    ), "Traced session did not log its pages and closing"


def test_session_hands_out_pages_from_its_pages() -> None:
    page = IdlePage(f"https://localhost/{random.randint(1, 99999)}")
    playwright = sync_playwright().start()
    session = PlaywrightSession(
        playwright,
        Chromium().browser(playwright, headless=True),
        CannedPages(page),
    )
    handed = session.page(page.url())
    session.close()
    assert handed is page, (
        "PlaywrightSession did not hand out a page from its pages"
    )
