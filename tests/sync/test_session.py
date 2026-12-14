# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
import re

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer
from playwright.sync_api import sync_playwright

from arana.console import FakeConsole
from arana.sync.engine import Chromium
from arana.sync.session import PwSession, Traced


def test_session_closes_its_browser() -> None:
    playwright = sync_playwright().start()
    browser = Chromium().browser(playwright, headless=True)
    PwSession(playwright, browser).close()
    assert not browser.is_connected(), "PwSession left its browser connected"


def test_session_opens_served_page() -> None:
    success_ok = 200
    server = Daemon(FakeHttpsServer(ContentGet("Hello, Session!")))
    server.start()
    playwright = sync_playwright().start()
    session = PwSession(
        playwright, Chromium().browser(playwright, headless=True)
    )
    status = session.page(f"https://localhost:{server.port()}").open().status()
    session.close()
    server.stop()
    assert status == success_ok, "PwSession failed to open a served page"


def test_traced_logs_pages_and_closing() -> None:
    console = FakeConsole()
    url = f"https://www.example.com/{random.randint(1, 99999)}"
    playwright = sync_playwright().start()
    session = Traced(
        PwSession(playwright, Chromium().browser(playwright, headless=True)),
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
