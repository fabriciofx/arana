# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from re import Pattern
from typing import Any, cast, final

from playwright.async_api import FrameLocator

from arana.aio.element import Element, PlaywrightElement


class Frame(ABC):
    """Frame of a page whose elements are read without blocking.

    +------------------------------------------------------+
    | An embedded document of a page, giving access to its |
    | elements by selector, role or test id.               |
    +------------------------------------------------------+
    """

    @abstractmethod
    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> Element:
        pass

    @abstractmethod
    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> Element:
        pass

    @abstractmethod
    def by_test_id(self, test_id: str) -> Element:
        pass


@final
class PlaywrightFrame(Frame):
    """Frame backed by an asynchronous Playwright frame locator.

    +-------------------------------------------------------+
    | An embedded document located by Playwright async API, |
    | handing out elements that await the browser.          |
    +-------------------------------------------------------+
    """

    def __init__(self, frame: FrameLocator) -> None:
        self.__frame = frame

    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> Element:
        return PlaywrightElement(
            self.__frame.locator(selector, has_text=has_text)
        )

    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> Element:
        return PlaywrightElement(
            self.__frame.get_by_role(role=cast("Any", role), name=name)
        )

    def by_test_id(self, test_id: str) -> Element:
        return PlaywrightElement(self.__frame.get_by_test_id(test_id))
