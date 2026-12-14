# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from typing import final

from playwright.async_api import Browser, Playwright


class Engine(ABC):
    """Kind of browser driven by Playwright.

    +--------------------------------------------------------------+
    | The rendering engine a browser runs on, able to launch a     |
    | browser of its kind through the asynchronous Playwright API. |
    +--------------------------------------------------------------+
    """

    @abstractmethod
    async def browser(
        self, playwright: Playwright, *, headless: bool
    ) -> Browser:
        pass

    @abstractmethod
    def name(self) -> str:
        pass


@final
class Chromium(Engine):
    """Chromium engine.

    +-----------------------------------------------------+
    | The engine behind Google Chrome and Microsoft Edge. |
    +-----------------------------------------------------+
    """

    async def browser(
        self, playwright: Playwright, *, headless: bool
    ) -> Browser:
        return await playwright.chromium.launch(headless=headless)

    def name(self) -> str:
        return "Chromium"


@final
class Firefox(Engine):
    """Firefox engine.

    +------------------------------------+
    | The engine behind Mozilla Firefox. |
    +------------------------------------+
    """

    async def browser(
        self, playwright: Playwright, *, headless: bool
    ) -> Browser:
        return await playwright.firefox.launch(headless=headless)

    def name(self) -> str:
        return "Firefox"


@final
class Webkit(Engine):
    """Webkit engine.

    +---------------------------------+
    | The engine behind Apple Safari. |
    +---------------------------------+
    """

    async def browser(
        self, playwright: Playwright, *, headless: bool
    ) -> Browser:
        return await playwright.webkit.launch(headless=headless)

    def name(self) -> str:
        return "Webkit"
