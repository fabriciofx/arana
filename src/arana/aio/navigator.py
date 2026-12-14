# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import final

from playwright.async_api import Browser, Playwright, async_playwright

import arana.aio.page
from arana.aio.engine import Engine
from arana.aio.page import FingerprintedPages, Page
from arana.console import Console, StdConsole


class Navigator(ABC):
    """Web browser driven without blocking.

    +----------------------------------------------------------+
    | A browser whose launching, page creation and closing are |
    | awaited, so it can live inside an asyncio event loop and |
    | serve many pages at the same time.                       |
    +----------------------------------------------------------+
    """

    @abstractmethod
    async def open(self, *, headless: bool = True) -> None:
        pass

    @abstractmethod
    async def close(self) -> None:
        pass

    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    async def page(self, url: str) -> Page:
        pass


@final
class Async(Navigator):
    """Browser driven by the asynchronous Playwright API.

    +-----------------------------------------------------------+
    | A browser of a given engine, launched without blocking by |
    | Playwright, that owns every page it creates and closes    |
    | them with itself.                                         |
    +-----------------------------------------------------------+
    """

    def __init__(self, engine: Engine) -> None:
        self.__engine = engine
        self.__pages: list[Page] = []

    async def open(self, *, headless: bool = True) -> None:
        self.__playwright: Playwright = await async_playwright().start()
        self.__browser: Browser = await self.__engine.browser(
            self.__playwright, headless=headless
        )

    async def close(self) -> None:
        for page in self.__pages:
            await page.close()
        await self.__browser.close()
        await self.__playwright.stop()

    def name(self) -> str:
        return self.__engine.name()

    async def page(self, url: str) -> Page:
        page = await FingerprintedPages(self.__browser).page(url)
        self.__pages.append(page)
        return page


@final
class Instrumented(Navigator):
    """Asynchronous browser that reports what it does.

    +---------------------------------------------------------+
    | Writes a timestamped line, in a given timezone, to a    |
    | console around each action of the browser it wraps, and |
    | hands out pages that report their own actions as well.  |
    +---------------------------------------------------------+
    """

    def __init__(
        self,
        browser: Navigator,
        hours: int = -3,
        console: Console = StdConsole(),
    ) -> None:
        self.__origin = browser
        self.__hours = hours
        self.__console = console

    async def open(self, *, headless: bool = True) -> None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Opening browser {self.name()}... ")
        await self.__origin.open(headless=headless)
        self.__console.logln("done.")

    async def close(self) -> None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Closing browser {self.name()}... ")
        await self.__origin.close()
        self.__console.logln("done.")

    def name(self) -> str:
        return self.__origin.name()

    async def page(self, url: str) -> Page:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Creating a new page... ")
        page = arana.aio.page.Logged(
            await self.__origin.page(url), self.__hours, self.__console
        )
        self.__console.logln("done.")
        return page


@final
class Headed(Navigator):
    """Asynchronous browser with a visible window.

    +----------------------------------------------------------+
    | Always opens the browser it wraps with its window shown, |
    | whatever headless mode is asked for.                     |
    +----------------------------------------------------------+
    """

    def __init__(self, browser: Navigator) -> None:
        self.__origin = browser

    async def open(self, *, headless: bool = True) -> None:
        await self.__origin.open(headless=False)

    async def close(self) -> None:
        await self.__origin.close()

    def name(self) -> str:
        return self.__origin.name()

    async def page(self, url: str) -> Page:
        return await self.__origin.page(url)
