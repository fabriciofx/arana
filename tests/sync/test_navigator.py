# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
import re
from datetime import datetime, timedelta, timezone

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.console import FakeConsole
from arana.sync.engine import Chromium, Firefox, Webkit
from arana.sync.navigator import Instrumented, Navigator, Sync


def status(navigator: Navigator) -> int:
    server = Daemon(FakeHttpsServer(ContentGet("Hello, Spider!")))
    server.start()
    session = navigator.session()
    page = session.page(f"https://localhost:{server.port()}")
    response = page.open()
    session.close()
    server.stop()
    return response.status()


def test_chromium_opens_page() -> None:
    success_ok = 200
    assert status(Sync(Chromium())) == success_ok, (
        "Chromium failed to open a served page"
    )


def test_firefox_opens_page() -> None:
    success_ok = 200
    assert status(Sync(Firefox())) == success_ok, (
        "Firefox failed to open a served page"
    )


def test_webkit_opens_page() -> None:
    success_ok = 200
    assert status(Sync(Webkit())) == success_ok, (
        "Webkit failed to open a served page"
    )


def test_instrumented_logs_opening_and_closing_the_browser() -> None:
    console = FakeConsole()
    session = Instrumented(Sync(Chromium()), console=console).session()
    session.close()
    assert re.search(
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Opening browser Chromium... "
        r"done.\n"
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Closing browser Chromium... "
        r"done.\n",
        console.stderr(),
    )


def test_instrumented_uses_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    before = datetime.now(zone).strftime("%H")
    session = Instrumented(Sync(Chromium()), hours, console).session()
    session.close()
    after = datetime.now(zone).strftime("%H")
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Instrumented navigator ignored the {hours} hours timezone offset"
    )
