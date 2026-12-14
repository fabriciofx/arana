# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import final

from playwright.async_api import Browser as AsyncRocket
from playwright.async_api import Playwright as AsyncPlaywright
from playwright.async_api import async_playwright
from playwright.sync_api import sync_playwright

import arana.page
from arana.console import Console, StdConsole
from arana.page import AsyncFingerprintedPages, AsyncPage, SyncPage, SyncPwPage


class SyncBrowser(ABC):
    @abstractmethod
    def open(self, *, headless: bool = True) -> None:
        pass

    @abstractmethod
    def close(self) -> None:
        pass

    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def page(self, url: str) -> SyncPage:
        pass


@final
class SyncChromium(SyncBrowser):
    def __init__(self) -> None:
        self.__playwright = sync_playwright().start()
        self.__pages: list[SyncPage] = []

    def open(self, *, headless: bool = True) -> None:
        self.__rocket = self.__playwright.chromium.launch(headless=headless)

    def close(self) -> None:
        for page in self.__pages:
            page.close()
        self.__rocket.close()
        self.__playwright.stop()

    def name(self) -> str:
        return "Chromium"

    def page(self, url: str) -> SyncPage:
        page = SyncPwPage(self.__rocket, url)
        self.__pages.append(page)
        return page


@final
class SyncFirefox(SyncBrowser):
    def __init__(self) -> None:
        self.__playwright = sync_playwright().start()
        self.__pages: list[SyncPage] = []

    def open(self, *, headless: bool = True) -> None:
        self.__rocket = self.__playwright.firefox.launch(headless=headless)

    def close(self) -> None:
        for page in self.__pages:
            page.close()
        self.__rocket.close()
        self.__playwright.stop()

    def name(self) -> str:
        return "Firefox"

    def page(self, url: str) -> SyncPage:
        page = SyncPwPage(self.__rocket, url)
        self.__pages.append(page)
        return page


@final
class SyncWebkit(SyncBrowser):
    def __init__(self) -> None:
        self.__playwright = sync_playwright().start()
        self.__pages: list[SyncPage] = []

    def open(self, *, headless: bool = True) -> None:
        self.__rocket = self.__playwright.webkit.launch(headless=headless)

    def close(self) -> None:
        for page in self.__pages:
            page.close()
        self.__rocket.close()
        self.__playwright.stop()

    def name(self) -> str:
        return "Webkit"

    def page(self, url: str) -> SyncPage:
        page = SyncPwPage(self.__rocket, url)
        self.__pages.append(page)
        return page


@final
class SyncLogged(SyncBrowser):
    def __init__(
        self,
        browser: SyncBrowser,
        hours: int = -3,
        console: Console = StdConsole(),
    ) -> None:
        self.__origin = browser
        self.__hours = hours
        self.__console = console

    def open(self, *, headless: bool = True) -> None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Opening browser {self.name()}... ")
        self.__origin.open(headless=headless)
        self.__console.logln("done.")

    def close(self) -> None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Closing browser {self.name()}... ")
        self.__origin.close()
        self.__console.logln("done.")

    def name(self) -> str:
        return self.__origin.name()

    def page(self, url: str) -> SyncPage:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Creating a new page... ")
        page = arana.page.SyncLogged(
            self.__origin.page(url), self.__hours, self.__console
        )
        self.__console.logln("done.")
        return page


@final
class SyncHeaded(SyncBrowser):
    def __init__(self, browser: SyncBrowser) -> None:
        self.__origin = browser

    def open(self, *, headless: bool = True) -> None:
        self.__origin.open(headless=False)

    def close(self) -> None:
        self.__origin.close()

    def name(self) -> str:
        return self.__origin.name()

    def page(self, url: str) -> SyncPage:
        return self.__origin.page(url)


class AsyncBrowser(ABC):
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
    async def page(self, url: str) -> AsyncPage:
        pass


@final
class AsyncChromium(AsyncBrowser):
    """Chromium browser driven without blocking.

    +-----------------------------------------------------------+
    | A Chromium instance launched by the Playwright async API, |
    | owning every page it creates and closing them with it.    |
    +-----------------------------------------------------------+
    """

    def __init__(self) -> None:
        self.__pages: list[AsyncPage] = []

    async def open(self, *, headless: bool = True) -> None:
        self.__playwright: AsyncPlaywright = await async_playwright().start()
        self.__rocket: AsyncRocket = await self.__playwright.chromium.launch(
            headless=headless
        )

    async def close(self) -> None:
        for page in self.__pages:
            await page.close()
        await self.__rocket.close()
        await self.__playwright.stop()

    def name(self) -> str:
        return "Chromium"

    async def page(self, url: str) -> AsyncPage:
        page = await AsyncFingerprintedPages(self.__rocket).page(url)
        self.__pages.append(page)
        return page


@final
class AsyncFirefox(AsyncBrowser):
    """Firefox browser driven without blocking.

    +----------------------------------------------------------+
    | A Firefox instance launched by the Playwright async API, |
    | owning every page it creates and closing them with it.   |
    +----------------------------------------------------------+
    """

    def __init__(self) -> None:
        self.__pages: list[AsyncPage] = []

    async def open(self, *, headless: bool = True) -> None:
        self.__playwright: AsyncPlaywright = await async_playwright().start()
        self.__rocket: AsyncRocket = await self.__playwright.firefox.launch(
            headless=headless
        )

    async def close(self) -> None:
        for page in self.__pages:
            await page.close()
        await self.__rocket.close()
        await self.__playwright.stop()

    def name(self) -> str:
        return "Firefox"

    async def page(self, url: str) -> AsyncPage:
        page = await AsyncFingerprintedPages(self.__rocket).page(url)
        self.__pages.append(page)
        return page


@final
class AsyncWebkit(AsyncBrowser):
    """Webkit browser driven without blocking.

    +---------------------------------------------------------+
    | A Webkit instance launched by the Playwright async API, |
    | owning every page it creates and closing them with it.  |
    +---------------------------------------------------------+
    """

    def __init__(self) -> None:
        self.__pages: list[AsyncPage] = []

    async def open(self, *, headless: bool = True) -> None:
        self.__playwright: AsyncPlaywright = await async_playwright().start()
        self.__rocket: AsyncRocket = await self.__playwright.webkit.launch(
            headless=headless
        )

    async def close(self) -> None:
        for page in self.__pages:
            await page.close()
        await self.__rocket.close()
        await self.__playwright.stop()

    def name(self) -> str:
        return "Webkit"

    async def page(self, url: str) -> AsyncPage:
        page = await AsyncFingerprintedPages(self.__rocket).page(url)
        self.__pages.append(page)
        return page


@final
class AsyncLogged(AsyncBrowser):
    """Asynchronous browser that reports what it does.

    +---------------------------------------------------------+
    | Writes a timestamped line, in a given timezone, to a    |
    | console around each action of the browser it wraps, and |
    | hands out pages that report their own actions as well.  |
    +---------------------------------------------------------+
    """

    def __init__(
        self,
        browser: AsyncBrowser,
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

    async def page(self, url: str) -> AsyncPage:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Creating a new page... ")
        page = arana.page.AsyncLogged(
            await self.__origin.page(url), self.__hours, self.__console
        )
        self.__console.logln("done.")
        return page


@final
class AsyncHeaded(AsyncBrowser):
    """Asynchronous browser with a visible window.

    +----------------------------------------------------------+
    | Always opens the browser it wraps with its window shown, |
    | whatever headless mode is asked for.                     |
    +----------------------------------------------------------+
    """

    def __init__(self, browser: AsyncBrowser) -> None:
        self.__origin = browser

    async def open(self, *, headless: bool = True) -> None:
        await self.__origin.open(headless=False)

    async def close(self) -> None:
        await self.__origin.close()

    def name(self) -> str:
        return self.__origin.name()

    async def page(self, url: str) -> AsyncPage:
        return await self.__origin.page(url)
