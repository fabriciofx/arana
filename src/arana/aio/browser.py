# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import final

from playwright.async_api import Browser as Rocket
from playwright.async_api import Playwright, async_playwright

import arana.aio.page
from arana.aio.page import FingerprintedPages, Page
from arana.console import Console, StdConsole


class Browser(ABC):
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
class Chromium(Browser):
    """Chromium browser driven without blocking.

    +-----------------------------------------------------------+
    | A Chromium instance launched by the Playwright async API, |
    | owning every page it creates and closing them with it.    |
    +-----------------------------------------------------------+
    """

    def __init__(self) -> None:
        self.__pages: list[Page] = []

    async def open(self, *, headless: bool = True) -> None:
        self.__playwright: Playwright = await async_playwright().start()
        self.__rocket: Rocket = await self.__playwright.chromium.launch(
            headless=headless
        )

    async def close(self) -> None:
        for page in self.__pages:
            await page.close()
        await self.__rocket.close()
        await self.__playwright.stop()

    def name(self) -> str:
        return "Chromium"

    async def page(self, url: str) -> Page:
        page = await FingerprintedPages(self.__rocket).page(url)
        self.__pages.append(page)
        return page


@final
class Firefox(Browser):
    """Firefox browser driven without blocking.

    +----------------------------------------------------------+
    | A Firefox instance launched by the Playwright async API, |
    | owning every page it creates and closing them with it.   |
    +----------------------------------------------------------+
    """

    def __init__(self) -> None:
        self.__pages: list[Page] = []

    async def open(self, *, headless: bool = True) -> None:
        self.__playwright: Playwright = await async_playwright().start()
        self.__rocket: Rocket = await self.__playwright.firefox.launch(
            headless=headless
        )

    async def close(self) -> None:
        for page in self.__pages:
            await page.close()
        await self.__rocket.close()
        await self.__playwright.stop()

    def name(self) -> str:
        return "Firefox"

    async def page(self, url: str) -> Page:
        page = await FingerprintedPages(self.__rocket).page(url)
        self.__pages.append(page)
        return page


@final
class Webkit(Browser):
    """Webkit browser driven without blocking.

    +---------------------------------------------------------+
    | A Webkit instance launched by the Playwright async API, |
    | owning every page it creates and closing them with it.  |
    +---------------------------------------------------------+
    """

    def __init__(self) -> None:
        self.__pages: list[Page] = []

    async def open(self, *, headless: bool = True) -> None:
        self.__playwright: Playwright = await async_playwright().start()
        self.__rocket: Rocket = await self.__playwright.webkit.launch(
            headless=headless
        )

    async def close(self) -> None:
        for page in self.__pages:
            await page.close()
        await self.__rocket.close()
        await self.__playwright.stop()

    def name(self) -> str:
        return "Webkit"

    async def page(self, url: str) -> Page:
        page = await FingerprintedPages(self.__rocket).page(url)
        self.__pages.append(page)
        return page


@final
class Logged(Browser):
    """Asynchronous browser that reports what it does.

    +---------------------------------------------------------+
    | Writes a timestamped line, in a given timezone, to a    |
    | console around each action of the browser it wraps, and |
    | hands out pages that report their own actions as well.  |
    +---------------------------------------------------------+
    """

    def __init__(
        self,
        browser: Browser,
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
class Headed(Browser):
    """Asynchronous browser with a visible window.

    +----------------------------------------------------------+
    | Always opens the browser it wraps with its window shown, |
    | whatever headless mode is asked for.                     |
    +----------------------------------------------------------+
    """

    def __init__(self, browser: Browser) -> None:
        self.__origin = browser

    async def open(self, *, headless: bool = True) -> None:
        await self.__origin.open(headless=False)

    async def close(self) -> None:
        await self.__origin.close()

    def name(self) -> str:
        return self.__origin.name()

    async def page(self, url: str) -> Page:
        return await self.__origin.page(url)
