# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from re import Pattern
from typing import Any, cast, final

from playwright.async_api import Page as AsyncPwpg
from playwright.sync_api import Page as Pwpg

from arana.element import (
    AsyncElement,
    AsyncPwElement,
    SyncElement,
    SyncPwElement,
)
from arana.frame import AsyncFrame, AsyncPwFrame, SyncFrame, SyncPwFrame


class SyncHtml(ABC):
    @abstractmethod
    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> SyncElement:
        pass

    @abstractmethod
    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> SyncElement:
        pass

    @abstractmethod
    def by_test_id(self, test_id: str) -> SyncElement:
        pass

    @abstractmethod
    def content(self) -> str:
        pass

    @abstractmethod
    def evaluate(self, expression: str) -> Any:
        pass

    @abstractmethod
    def frame(self, selector: str) -> SyncFrame:
        pass


@final
class SyncPwHtml(SyncHtml):
    def __init__(self, pwpg: Pwpg) -> None:
        self.__pwpg = pwpg

    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> SyncElement:
        return SyncPwElement(self.__pwpg.locator(selector, has_text=has_text))

    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> SyncElement:
        return SyncPwElement(
            self.__pwpg.get_by_role(role=cast("Any", role), name=name)
        )

    def by_test_id(self, test_id: str) -> SyncElement:
        return SyncPwElement(self.__pwpg.get_by_test_id(test_id))

    def content(self) -> str:
        return self.__pwpg.content()

    def evaluate(self, expression: str) -> Any:
        return self.__pwpg.evaluate(expression)

    def frame(self, selector: str) -> SyncFrame:
        return SyncPwFrame(self.__pwpg.frame_locator(selector))


@final
class SyncPlainHtml(SyncHtml):
    def __init__(self, content: str) -> None:
        self.__content = content

    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> SyncElement:
        msg = "PlainHtml does not support element()"
        raise NotImplementedError(msg)

    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> SyncElement:
        msg = "PlainHtml does not support by_role()"
        raise NotImplementedError(msg)

    def by_test_id(self, test_id: str) -> SyncElement:
        msg = "PlainHtml does not support by_test_id()"
        raise NotImplementedError(msg)

    def content(self) -> str:
        return self.__content

    def evaluate(self, expression: str) -> Any:
        msg = "PlainHtml does not support evaluate()"
        raise NotImplementedError(msg)

    def frame(self, selector: str) -> SyncFrame:
        msg = "PlainHtml does not support frame()"
        raise NotImplementedError(msg)


class AsyncHtml(ABC):
    """Document of a page read without blocking.

    +----------------------------------------------------------+
    | The HTML of a page, giving access to its elements and    |
    | frames, and awaiting its content and script evaluations. |
    +----------------------------------------------------------+
    """

    @abstractmethod
    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> AsyncElement:
        pass

    @abstractmethod
    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> AsyncElement:
        pass

    @abstractmethod
    def by_test_id(self, test_id: str) -> AsyncElement:
        pass

    @abstractmethod
    async def content(self) -> str:
        pass

    @abstractmethod
    async def evaluate(self, expression: str) -> Any:
        pass

    @abstractmethod
    def frame(self, selector: str) -> AsyncFrame:
        pass


@final
class AsyncPwHtml(AsyncHtml):
    """Document backed by an asynchronous Playwright page.

    +------------------------------------------------------+
    | The live document of a Playwright async page, always |
    | reflecting the current state of the browser.         |
    +------------------------------------------------------+
    """

    def __init__(self, pwpg: AsyncPwpg) -> None:
        self.__pwpg = pwpg

    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> AsyncElement:
        return AsyncPwElement(self.__pwpg.locator(selector, has_text=has_text))

    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> AsyncElement:
        return AsyncPwElement(
            self.__pwpg.get_by_role(role=cast("Any", role), name=name)
        )

    def by_test_id(self, test_id: str) -> AsyncElement:
        return AsyncPwElement(self.__pwpg.get_by_test_id(test_id))

    async def content(self) -> str:
        return await self.__pwpg.content()

    async def evaluate(self, expression: str) -> Any:
        return await self.__pwpg.evaluate(expression)

    def frame(self, selector: str) -> AsyncFrame:
        return AsyncPwFrame(self.__pwpg.frame_locator(selector))


@final
class AsyncPlainHtml(AsyncHtml):
    """Document made of a fixed text.

    +-------------------------------------------------------+
    | A static HTML text with no browser behind it, so only |
    | its content is available.                             |
    +-------------------------------------------------------+
    """

    def __init__(self, content: str) -> None:
        self.__content = content

    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> AsyncElement:
        msg = f"AsyncPlainHtml does not support element() for '{selector}'"
        raise NotImplementedError(msg)

    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> AsyncElement:
        msg = f"AsyncPlainHtml does not support by_role() for '{role}'"
        raise NotImplementedError(msg)

    def by_test_id(self, test_id: str) -> AsyncElement:
        msg = f"AsyncPlainHtml does not support by_test_id() for '{test_id}'"
        raise NotImplementedError(msg)

    async def content(self) -> str:
        return self.__content

    async def evaluate(self, expression: str) -> Any:
        msg = f"AsyncPlainHtml does not support evaluate() for '{expression}'"
        raise NotImplementedError(msg)

    def frame(self, selector: str) -> AsyncFrame:
        msg = f"AsyncPlainHtml does not support frame() for '{selector}'"
        raise NotImplementedError(msg)
