# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import final

from playwright.async_api import Browser, Playwright

from arana.aio.page import FingerprintedPages, Logged, Page
from arana.console import Console, StdConsole


class Session(ABC):
    """Opened browser handing out pages without blocking.

    +---------------------------------------------------------+
    | A browser that is already running, from which pages are |
    | created until the session is closed, taking every page  |
    | with it.                                                |
    +---------------------------------------------------------+
    """

    @abstractmethod
    async def page(self, url: str) -> Page:
        pass

    @abstractmethod
    async def close(self) -> None:
        pass


@final
class PwSession(Session):
    """Session over a browser launched by Playwright.

    +-------------------------------------------------------------+
    | A running Playwright browser, together with the Playwright  |
    | instance that launched it, both stopped when the session is |
    | closed. Closing the browser also closes every page and      |
    | context it created.                                         |
    +-------------------------------------------------------------+
    """

    def __init__(self, playwright: Playwright, browser: Browser) -> None:
        self.__playwright = playwright
        self.__browser = browser

    async def page(self, url: str) -> Page:
        return await FingerprintedPages(self.__browser).page(url)

    async def close(self) -> None:
        await self.__browser.close()
        await self.__playwright.stop()


@final
class Traced(Session):
    """Session that reports what it does.

    +---------------------------------------------------------+
    | Writes a timestamped line, in a given timezone, to a    |
    | console around each action of the session it wraps, and |
    | hands out pages that report their own actions as well.  |
    +---------------------------------------------------------+
    """

    def __init__(
        self,
        session: Session,
        name: str,
        hours: int = -3,
        console: Console = StdConsole(),
    ) -> None:
        self.__origin = session
        self.__name = name
        self.__hours = hours
        self.__console = console

    async def page(self, url: str) -> Page:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Creating a new page... ")
        page = Logged(
            await self.__origin.page(url), self.__hours, self.__console
        )
        self.__console.logln("done.")
        return page

    async def close(self) -> None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Closing browser {self.__name}... ")
        await self.__origin.close()
        self.__console.logln("done.")
