# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from __future__ import annotations

from abc import ABC, abstractmethod
from typing import TYPE_CHECKING, final

if TYPE_CHECKING:
    from playwright.async_api import Locator as AsyncLocator
    from playwright.sync_api import Locator


class SyncElement(ABC):
    @abstractmethod
    def text(self) -> str:
        pass

    @abstractmethod
    def texts(self) -> list[str]:
        pass

    @abstractmethod
    def visible(self) -> bool:
        pass

    @abstractmethod
    def click(self) -> None:
        pass

    @abstractmethod
    def count(self) -> int:
        pass

    @abstractmethod
    def nth(self, index: int) -> SyncElement:
        pass

    @abstractmethod
    def attribute(self, name: str) -> str:
        pass


@final
class SyncPwElement(SyncElement):
    def __init__(self, locator: Locator) -> None:
        self.__locator = locator

    def text(self) -> str:
        txt = ""
        if self.__locator.count() > 1:
            txt = self.__locator.nth(0).inner_text()
        else:
            txt = self.__locator.inner_text()
        return txt

    def texts(self) -> list[str]:
        return self.__locator.all_inner_texts()

    def visible(self) -> bool:
        return self.__locator.is_visible()

    def click(self) -> None:
        self.__locator.click()

    def count(self) -> int:
        return self.__locator.count()

    def nth(self, index: int) -> SyncElement:
        return SyncPwElement(self.__locator.nth(index))

    def attribute(self, name: str) -> str:
        attribute: str | None = self.__locator.get_attribute(name)
        if attribute is None:
            attribute = ""
        return attribute


class AsyncElement(ABC):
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
    def nth(self, index: int) -> AsyncElement:
        pass

    @abstractmethod
    async def attribute(self, name: str) -> str:
        pass


@final
class AsyncPwElement(AsyncElement):
    """Element backed by an asynchronous Playwright locator.

    +-------------------------------------------------------+
    | Nodes found by a Playwright locator of the async API, |
    | reading the first match when the selector finds many. |
    +-------------------------------------------------------+
    """

    def __init__(self, locator: AsyncLocator) -> None:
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

    def nth(self, index: int) -> AsyncElement:
        return AsyncPwElement(self.__locator.nth(index))

    async def attribute(self, name: str) -> str:
        attribute = await self.__locator.get_attribute(name)
        return attribute if attribute is not None else ""
