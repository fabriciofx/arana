# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import random
from typing import final


@final
class RandomWait:
    """Random wait that yields to the event loop.

    +-----------------------------------------------------------+
    | A pause of a random number of seconds between a minimum   |
    | and a maximum, inclusive, that suspends only the awaiting |
    | coroutine instead of blocking the whole event loop.       |
    +-----------------------------------------------------------+
    """

    def __init__(self, min_secs: int = 1, max_secs: int = 10) -> None:
        self.__min_secs = min_secs
        self.__max_secs = max_secs

    async def run(self) -> None:
        await asyncio.sleep(
            random.randrange(self.__min_secs, self.__max_secs + 1)
        )
