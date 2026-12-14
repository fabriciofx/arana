# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
import time
from typing import final


@final
class RandomWait:
    """Random wait that blocks the caller.

    +-----------------------------------------------------------+
    | A pause of a random number of seconds between a minimum   |
    | and a maximum, inclusive, that blocks the calling thread. |
    +-----------------------------------------------------------+
    """

    def __init__(self, min_secs: int = 1, max_secs: int = 10) -> None:
        self.__min_secs = min_secs
        self.__max_secs = max_secs

    def run(self) -> None:
        time.sleep(random.randrange(self.__min_secs, self.__max_secs + 1))
