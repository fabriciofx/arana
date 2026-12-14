# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
"""Load and save the settings a scraper keeps between runs."""

import json
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, final


class Config(ABC):
    """Settings kept between runs of a scraper.

    +------------------------------------------------------------+
    | A dictionary of values that a scraper loads when it starts |
    | and saves when it wants to remember them, such as the last |
    | page it visited.                                           |
    +------------------------------------------------------------+
    """

    @abstractmethod
    def load(self) -> dict[str, Any]:
        """Load the settings.

        Returns:
            dict[str, Any]: the settings as a dictionary

        """
        pass

    @abstractmethod
    def save(self, data: dict[str, Any]) -> None:
        """Save the settings, replacing the ones saved before.

        Args:
            data: the settings as a dictionary

        """
        pass

    @abstractmethod
    def __str__(self) -> str:
        """Describe where the settings are kept.

        Returns:
            str: a textual description of the settings

        """
        pass


@final
class FileConfig(Config):
    """Settings stored in a JSON file.

    +------------------------------------------------------------+
    | A dictionary written as JSON to a file, which must exist   |
    | before it is loaded, and is created or overwritten when it |
    | is saved.                                                  |
    +------------------------------------------------------------+
    """

    def __init__(self, filename: str = ".aranarc") -> None:
        """Initialize settings stored in a JSON file.

        Args:
            filename (str, optional): The path of the JSON file. Defaults to
            '.aranarc'.

        """
        self.__filename = filename

    def load(self) -> dict[str, Any]:
        """Load the settings.

        Returns:
            dict[str, Any]: the settings as a dictionary

        """
        return json.loads(Path(self.__filename).read_text(encoding="utf-8"))

    def save(self, data: dict[str, Any]) -> None:
        """Save the settings as JSON in the file, creating or overwriting it.

        Args:
            data: the settings as a dictionary

        """
        Path(self.__filename).write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8"
        )

    def __str__(self) -> str:
        """Describe the file the settings are kept in.

        Returns:
            str: the path of the JSON file

        """
        return self.__filename


@final
class FakeConfig(Config):
    """Settings kept in memory.

    +--------------------------------------------------------------+
    | A dictionary that lives only as long as the object, standing |
    | for a configuration file in tests.                           |
    +--------------------------------------------------------------+
    """

    def __init__(self, data: dict[str, Any]) -> None:
        self.__data = data

    def load(self) -> dict[str, Any]:
        """Load the settings.

        Returns:
            dict[str, Any]: the settings as a dictionary

        """
        return self.__data

    def save(self, data: dict[str, Any]) -> None:
        """Keep the settings in memory, replacing the ones kept before.

        Args:
            data: the settings as a dictionary

        """
        self.__data = data

    def __str__(self) -> str:
        """Describe the settings kept in memory.

        Returns:
            str: the settings as text

        """
        return str(self.__data)
