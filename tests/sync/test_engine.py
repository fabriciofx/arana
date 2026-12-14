# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from playwright.sync_api import sync_playwright

from arana.sync.engine import Chromium, Engine, Firefox, Webkit


def kind(engine: Engine) -> str:
    playwright = sync_playwright().start()
    browser = engine.browser(playwright, headless=True)
    name = browser.browser_type.name
    browser.close()
    playwright.stop()
    return name


def test_chromium_launches_chromium() -> None:
    assert kind(Chromium()) == "chromium", (
        "Chromium engine launched a browser other than chromium"
    )


def test_firefox_launches_firefox() -> None:
    assert kind(Firefox()) == "firefox", (
        "Firefox engine launched a browser other than firefox"
    )


def test_webkit_launches_webkit() -> None:
    assert kind(Webkit()) == "webkit", (
        "Webkit engine launched a browser other than webkit"
    )
