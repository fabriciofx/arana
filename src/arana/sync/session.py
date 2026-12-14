# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import final

from playwright.sync_api import Browser, Playwright

from arana.console import Console, StdConsole
from arana.sync.page import Logged, Page, PwPage


class Session(ABC):
    """Opened browser handing out pages synchronously.

    +---------------------------------------------------------+
    | A browser that is already running, from which pages are |
    | created until the session is closed, taking every page  |
    | with it.                                                |
    +---------------------------------------------------------+
    """

    @abstractmethod
    def page(self, url: str) -> Page:
        pass

    @abstractmethod
    def close(self) -> None:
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

    def page(self, url: str) -> Page:
        return PwPage(self.__browser, url)

    def close(self) -> None:
        self.__browser.close()
        self.__playwright.stop()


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

    def page(self, url: str) -> Page:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Creating a new page... ")
        page = Logged(self.__origin.page(url), self.__hours, self.__console)
        self.__console.logln("done.")
        return page

    def close(self) -> None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Closing browser {self.__name}... ")
        self.__origin.close()
        self.__console.logln("done.")
