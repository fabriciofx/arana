# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
import re
from datetime import datetime, timedelta, timezone

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.console import FakeConsole
from arana.sync.browser import Chromium
from arana.sync.content import ContentText, Logged


def test_refine() -> None:
    success_ok = 200
    text = "It works!"
    browser = Chromium()
    browser.open()
    server = Daemon(FakeHttpsServer(ContentGet(text)))
    server.start()
    url = f"https://localhost:{server.port()}"
    page = browser.page(url)
    response = page.open()
    result = ContentText(url).refine(response)
    assert response.status() == success_ok
    assert result["text"] == text
    page.close()
    server.stop()
    browser.close()


def test_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    browser = Chromium()
    browser.open()
    server = Daemon(FakeHttpsServer(ContentGet("Jiminy Cricket")))
    server.start()
    url = f"https://localhost:{server.port()}"
    page = browser.page(url)
    response = page.open()
    before = datetime.now(zone).strftime("%H")
    Logged(ContentText(url), hours, console).refine(response)
    after = datetime.now(zone).strftime("%H")
    page.close()
    server.stop()
    browser.close()
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Logged content ignored the {hours} hours timezone offset"
    )
