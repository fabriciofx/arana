# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from re import Pattern
from typing import Any, cast, final

from playwright.sync_api import Page as Pwpg

from arana.sync.element import Element, PlaywrightElement
from arana.sync.frame import Frame, PlaywrightFrame


class Html(ABC):
    """Document of a page.

    +-------------------------------------------------------+
    | The HTML of a page, giving access to its elements and |
    | frames, its content and script evaluations.           |
    +-------------------------------------------------------+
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

    @abstractmethod
    def content(self) -> str:
        pass

    @abstractmethod
    def evaluate(self, expression: str) -> Any:
        pass

    @abstractmethod
    def frame(self, selector: str) -> Frame:
        pass


@final
class PlaywrightHtml(Html):
    """Document backed by a synchronous Playwright page.

    +-----------------------------------------------------+
    | The live document of a Playwright sync page, always |
    | reflecting the current state of the browser.        |
    +-----------------------------------------------------+
    """

    def __init__(self, pwpg: Pwpg) -> None:
        self.__pwpg = pwpg

    def element(
        self, selector: str, *, has_text: str | Pattern[str] | None = None
    ) -> Element:
        return PlaywrightElement(
            self.__pwpg.locator(selector, has_text=has_text)
        )

    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> Element:
        return PlaywrightElement(
            self.__pwpg.get_by_role(role=cast("Any", role), name=name)
        )

    def by_test_id(self, test_id: str) -> Element:
        return PlaywrightElement(self.__pwpg.get_by_test_id(test_id))

    def content(self) -> str:
        return self.__pwpg.content()

    def evaluate(self, expression: str) -> Any:
        return self.__pwpg.evaluate(expression)

    def frame(self, selector: str) -> Frame:
        return PlaywrightFrame(self.__pwpg.frame_locator(selector))


@final
class PlainHtml(Html):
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
    ) -> Element:
        msg = "PlainHtml does not support element()"
        raise NotImplementedError(msg)

    def by_role(
        self, role: str, *, name: str | Pattern[str] | None = None
    ) -> Element:
        msg = "PlainHtml does not support by_role()"
        raise NotImplementedError(msg)

    def by_test_id(self, test_id: str) -> Element:
        msg = "PlainHtml does not support by_test_id()"
        raise NotImplementedError(msg)

    def content(self) -> str:
        return self.__content

    def evaluate(self, expression: str) -> Any:
        msg = "PlainHtml does not support evaluate()"
        raise NotImplementedError(msg)

    def frame(self, selector: str) -> Frame:
        msg = "PlainHtml does not support frame()"
        raise NotImplementedError(msg)
