# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from browserforge.fingerprints import FingerprintGenerator
from fake_https_server.request import ContentGet
from fake_https_server.server import Daemonized, FakeHttpsServer
from playwright.sync_api import sync_playwright

from arana.sync.engine import Chromium
from arana.sync.pages import FingerprintedPages


def test_fingerprinted_pages_hide_the_headless_browser() -> None:
    server = Daemonized(FakeHttpsServer(ContentGet("Who goes there?")))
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


def test_fingerprinted_pages_use_the_given_fingerprints() -> None:
    server = Daemonized(FakeHttpsServer(ContentGet("Who goes there?")))
    server.start()
    playwright = sync_playwright().start()
    browser = Chromium().browser(playwright, headless=True)
    page = FingerprintedPages(
        browser, FingerprintGenerator(browser="firefox", os="linux")
    ).page(f"https://localhost:{server.port()}")
    agent = page.open().html().evaluate("navigator.userAgent")
    browser.close()
    playwright.stop()
    server.stop()
    assert "Firefox" in agent, (
        f"FingerprintedPages ignored the given fingerprints in '{agent}'"
    )
