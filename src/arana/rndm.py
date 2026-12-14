# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
from typing import final

"""Generate random integer numbers."""


@final
class RandomInt:
    """Source of random integers.

    +------------------------------------------------------------+
    | Draws one integer, or every integer shuffled, from a range |
    | whose both ends are included.                              |
    +------------------------------------------------------------+
    """

    def value(self, start: int, end: int) -> int:
        """Generate a random integer number between two integer numbers inclusive.

        Args:
            start (int): start number interval
            end (int): end number interval

        Returns:
            int: a random integer number between start and end inclusive

        """
        return random.randrange(start, end + 1)

    def values(self, start: int, end: int) -> list[int]:
        """Generate a list of integer random numbers between two integer numbers inclusive.

        Args:
            start (int): start number interval
            end (int): end number interval

        Returns:
            list[int]: a list of integer numbers between start and end inclusive

        """
        return random.sample(range(start, end + 1), end - start + 1)
