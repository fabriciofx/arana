# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
import re
from datetime import datetime, timedelta, timezone

from arana.timestamp import ZonedTimestamp


def test_zoned_timestamp_uses_given_offset() -> None:
    hours = random.randint(-12, 14)
    zone = timezone(timedelta(hours=hours))
    before = datetime.now(zone).strftime("%H")
    text = ZonedTimestamp(hours).text()
    after = datetime.now(zone).strftime("%H")
    assert text[:2] in {before, after}, (
        f"ZonedTimestamp ignored the {hours} hours timezone offset"
    )


def test_zoned_timestamp_shows_time_with_microseconds() -> None:
    assert re.fullmatch(
        r"[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}",
        ZonedTimestamp(random.randint(-12, 14)).text(),
    ), "ZonedTimestamp did not show the time with microseconds"
