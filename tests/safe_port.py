# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from typing import final

from random_port import Port, RandomTcpPort


@final
class SafePort(Port):
    """Random free TCP port that browsers agree to open.

    +------------------------------------------------------------+
    | A port drawn between 10081 and 32767, above every port     |
    | Chromium and Firefox refuse as unsafe, such as 1719, 4190  |
    | and 10080, and below the ephemeral ports Linux and macOS   |
    | give to outgoing connections.                              |
    +------------------------------------------------------------+
    """

    def value(self) -> int:
        return RandomTcpPort(begin=10081, end=32767).value()
