# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from re import Pattern
from typing import Any, cast, final

from playwright.async_api import FrameLocator as AsyncFrameLocator
from playwright.sync_api import FrameLocator

from arana.element import (
    AsyncElement,
    AsyncPwElement,
    SyncElement,
    SyncPwElement,
)


class SyncFrame(ABC):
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


@final
class SyncPwFrame(SyncFrame):
    def __init__(self, frame: FrameLocator) -> None:
        self.__frame = frame

    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> SyncElement:
        return SyncPwElement(self.__frame.locator(selector, has_text=has_text))

    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> SyncElement:
        return SyncPwElement(
            self.__frame.get_by_role(role=cast("Any", role), name=name)
        )

    def by_test_id(self, test_id: str) -> SyncElement:
        return SyncPwElement(self.__frame.get_by_test_id(test_id))


class AsyncFrame(ABC):
    """Frame of a page whose elements are read without blocking.

    +------------------------------------------------------+
    | An embedded document of a page, giving access to its |
    | elements by selector, role or test id.               |
    +------------------------------------------------------+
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


@final
class AsyncPwFrame(AsyncFrame):
    """Frame backed by an asynchronous Playwright frame locator.

    +-------------------------------------------------------+
    | An embedded document located by Playwright async API, |
    | handing out elements that await the browser.          |
    +-------------------------------------------------------+
    """

    def __init__(self, frame: AsyncFrameLocator) -> None:
        self.__frame = frame

    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> AsyncElement:
        return AsyncPwElement(self.__frame.locator(selector, has_text=has_text))

    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> AsyncElement:
        return AsyncPwElement(
            self.__frame.get_by_role(role=cast("Any", role), name=name)
        )

    def by_test_id(self, test_id: str) -> AsyncElement:
        return AsyncPwElement(self.__frame.get_by_test_id(test_id))
