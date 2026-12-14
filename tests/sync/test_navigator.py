# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
import re
from datetime import datetime, timedelta, timezone

from arana.console import FakeConsole
from arana.sync.engine import Chromium, Firefox, Webkit
from arana.sync.navigator import Instrumented, Sync


def test_chromium() -> None:
    browser = Sync(Chromium())
    browser.open()
    browser.close()


def test_firefox() -> None:
    browser = Sync(Firefox())
    browser.open()
    browser.close()


def test_webkit() -> None:
    browser = Sync(Webkit())
    browser.open()
    browser.close()


def test_logged() -> None:
    console = FakeConsole()
    browser = Instrumented(Sync(Chromium()), console=console)
    browser.open()
    browser.close()
    assert re.search(
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Opening browser Chromium... "
        r"done.\n"
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Closing browser Chromium... "
        r"done.\n",
        console.stderr(),
    )


def test_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    browser = Instrumented(Sync(Chromium()), hours, console)
    before = datetime.now(zone).strftime("%H")
    browser.open()
    browser.close()
    after = datetime.now(zone).strftime("%H")
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Instrumented navigator ignored the {hours} hours timezone offset"
    )
