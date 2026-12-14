# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import final


class Timestamp(ABC):
    """Moment written at the start of a log line.

    +-----------------------------------------------------+
    | The time a log message is written, as the text that |
    | prefixes the message.                               |
    +-----------------------------------------------------+
    """

    @abstractmethod
    def text(self) -> str:
        pass


@final
class ZonedTimestamp(Timestamp):
    """Current time in a fixed UTC offset.

    +----------------------------------------------------------+
    | The time of the moment it is read, in a timezone a given |
    | number of hours away from UTC, down to the microsecond.  |
    +----------------------------------------------------------+
    """

    def __init__(self, hours: int) -> None:
        self.__hours = hours

    def text(self) -> str:
        zone = timezone(timedelta(hours=self.__hours))
        return datetime.now(zone).strftime("%H:%M:%S.%f")


@final
class FakeTimestamp(Timestamp):
    """Timestamp with a fixed text.

    +-----------------------------------------------------+
    | Always the same given text, whatever the time, so   |
    | tests can tell exactly what a log line starts with. |
    +-----------------------------------------------------+
    """

    def __init__(self, text: str) -> None:
        self.__text = text

    def text(self) -> str:
        return self.__text
