# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
import re

from fake_https_server.request import ContentGet
from fake_https_server.server import Daemon, FakeHttpsServer

from arana.console import FakeConsole
from arana.sync.engine import Chromium, Firefox, Webkit
from arana.sync.navigator import Instrumented, Navigator, Sync
from arana.timestamp import FakeTimestamp
from tests.safe_port import SafePort


def status(navigator: Navigator) -> int:
    server = Daemon(
        FakeHttpsServer(ContentGet("Hello, Spider!"), port=SafePort())
    )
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


def test_instrumented_writes_the_given_timestamp() -> None:
    stamp = (
        f"{random.randint(0, 23):02}:{random.randint(0, 59):02}:"
        f"{random.randint(0, 59):02}.{random.randint(0, 999999):06}"
    )
    console = FakeConsole()
    session = Instrumented(
        Sync(Chromium()), FakeTimestamp(stamp), console
    ).session()
    session.close()
    assert console.stderr().startswith(f"[{stamp}] "), (
        "Instrumented navigator did not write the timestamp it was given"
    )
