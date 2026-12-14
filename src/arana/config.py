# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
"""Config: load and save config parameters from a config file.

Returns:
    Config: a Config

"""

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
        """Load the config params.

        Returns:
            dict[str, Any]: a dictionary with code and pages

        """
        pass

    @abstractmethod
    def save(self, data: dict[str, Any]) -> None:
        """Save the config params in a file.

        Args:
            data: a dictionary with code and pages

        """
        pass

    @abstractmethod
    def __str__(self) -> str:
        """Convert the object in a string.

        Returns:
            str: the config file content as a string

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
        """Initialize a Config.

        Args:
            filename (str, optional): The config filename. Defaults to
            '.aranarc'.

        """
        self.__filename = filename

    def load(self) -> dict[str, Any]:
        """Load the config params.

        Returns:
            dict[str, Any]: a dictionary with code and pages

        """
        return json.loads(Path(self.__filename).read_text(encoding="utf-8"))

    def save(self, data: dict[str, Any]) -> None:
        """Save the config params in a file.

        Args:
            data: a dictionary with code and pages

        """
        Path(self.__filename).write_text(
            json.dumps(data, ensure_ascii=False), encoding="utf-8"
        )

    def __str__(self) -> str:
        """Convert the object in a string.

        Returns:
            str: the config file content as a string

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
        """Load the config params.

        Returns:
            dict[str, Any]: a dictionary with code and pages

        """
        return self.__data

    def save(self, data: dict[str, Any]) -> None:
        """Save the config params in a file.

        Args:
            data: a dictionary with code and pages

        """
        self.__data = data

    def __str__(self) -> str:
        """Convert the object in a string.

        Returns:
            str: the config file content as a string

        """
        return str(self.__data)
