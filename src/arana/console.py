# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
"""Console: module to operate a console."""

import sys
from abc import ABC, abstractmethod
from typing import final


class Console(ABC):
    """Place where a scraper writes its messages.

    +----------------------------------------------------------+
    | Two output streams: one for results and one for log      |
    | messages, each written with or without a line break, and |
    | readable back when they are kept.                        |
    +----------------------------------------------------------+
    """

    @abstractmethod
    def print(self, message: str) -> None:
        pass

    @abstractmethod
    def println(self, message: str) -> None:
        pass

    @abstractmethod
    def log(self, message: str) -> None:
        pass

    @abstractmethod
    def logln(self, message: str) -> None:
        pass

    @abstractmethod
    def stdout(self) -> str:
        pass

    @abstractmethod
    def stderr(self) -> str:
        pass


@final
class StdConsole(Console):
    """Console of the running process.

    +-----------------------------------------------------------+
    | Writes results to the standard output and log messages to |
    | the standard error, flushing them at once, and keeps      |
    | nothing to read back.                                     |
    +-----------------------------------------------------------+
    """

    def print(self, message: str) -> None:
        """Print a message flushed and without end in stdout.

        Args:
            message (str): a message

        """
        print(message, end="", flush=True)

    def println(self, message: str) -> None:
        """Print a message flushed in stdout.

        Args:
            message (str): a message

        """
        print(message, flush=True)

    def log(self, message: str) -> None:
        """Print a message flushed and without end in stderr.

        Args:
            message (str): a message

        """
        print(message, end="", flush=True, file=sys.stderr)

    def logln(self, message: str) -> None:
        """Print a message flushed and without end in stdout.

        Args:
            message (str): a message

        """
        print(message, flush=True, file=sys.stderr)

    def stdout(self) -> str:
        return ""

    def stderr(self) -> str:
        return ""


@final
class FakeConsole(Console):
    """Console kept in memory.

    +---------------------------------------------------------+
    | Collects every message written to it, so tests can read |
    | back the results and the log messages.                  |
    +---------------------------------------------------------+
    """

    def __init__(self) -> None:
        self.__stdout: list[str] = []
        self.__stderr: list[str] = []

    def print(self, message: str) -> None:
        self.__stdout.append(message)

    def println(self, message: str) -> None:
        self.__stdout.append(f"{message}\n")

    def log(self, message: str) -> None:
        self.__stderr.append(message)

    def logln(self, message: str) -> None:
        self.__stderr.append(f"{message}\n")

    def stdout(self) -> str:
        return "".join(self.__stdout)

    def stderr(self) -> str:
        return "".join(self.__stderr)
