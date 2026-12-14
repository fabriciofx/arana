# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
import time
from typing import final


@final
class RandomWait:
    def __init__(self, min_secs: int = 1, max_secs: int = 10) -> None:
        self.__min_secs = min_secs
        self.__max_secs = max_secs

    def run(self) -> None:
        time.sleep(random.randrange(self.__min_secs, self.__max_secs + 1))
