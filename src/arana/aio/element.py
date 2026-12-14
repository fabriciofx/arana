# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from playwright.async_api import Locator


class Element(ABC):
    """Element of a page read without blocking.

    +----------------------------------------------------------+
    | One or more nodes of a page matched by a selector, whose |
    | text, visibility and attributes are awaited from the     |
    | browser instead of blocking the event loop.              |
    +----------------------------------------------------------+
    """

    @abstractmethod
    async def text(self) -> str:
        pass

    @abstractmethod
    async def texts(self) -> list[str]:
        pass

    @abstractmethod
    async def visible(self) -> bool:
        pass

    @abstractmethod
    async def click(self) -> None:
        pass

    @abstractmethod
    async def count(self) -> int:
        pass

    @abstractmethod
    def nth(self, index: int) -> Element:
        pass

    @abstractmethod
    async def attribute(self, name: str) -> str:
        pass


@final
class PlaywrightElement(Element):
    """Element backed by an asynchronous Playwright locator.

    +-------------------------------------------------------+
    | Nodes found by a Playwright locator of the async API, |
    | reading the first match when the selector finds many. |
    +-------------------------------------------------------+
    """

    def __init__(self, locator: Locator) -> None:
        self.__locator = locator

    async def text(self) -> str:
        if await self.__locator.count() > 1:
            return await self.__locator.nth(0).inner_text()
        return await self.__locator.inner_text()

    async def texts(self) -> list[str]:
        return await self.__locator.all_inner_texts()

    async def visible(self) -> bool:
        return await self.__locator.is_visible()

    async def click(self) -> None:
        await self.__locator.click()

    async def count(self) -> int:
        return await self.__locator.count()

    def nth(self, index: int) -> Element:
        return PlaywrightElement(self.__locator.nth(index))

    async def attribute(self, name: str) -> str:
        attribute = await self.__locator.get_attribute(name)
        return attribute if attribute is not None else ""
