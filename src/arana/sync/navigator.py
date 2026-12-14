# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import final

from playwright.sync_api import sync_playwright

import arana.sync.page
from arana.console import Console, StdConsole
from arana.sync.engine import Engine
from arana.sync.page import Page, PwPage


class Navigator(ABC):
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
    def page(self, url: str) -> Page:
        pass


@final
class Sync(Navigator):
    """Browser driven by the synchronous Playwright API.

    +-----------------------------------------------------------+
    | A browser of a given engine, launched by Playwright, that |
    | owns every page it creates and closes them with itself.   |
    +-----------------------------------------------------------+
    """

    def __init__(self, engine: Engine) -> None:
        self.__engine = engine
        self.__playwright = sync_playwright().start()
        self.__pages: list[Page] = []

    def open(self, *, headless: bool = True) -> None:
        self.__browser = self.__engine.browser(
            self.__playwright, headless=headless
        )

    def close(self) -> None:
        for page in self.__pages:
            page.close()
        self.__browser.close()
        self.__playwright.stop()

    def name(self) -> str:
        return self.__engine.name()

    def page(self, url: str) -> Page:
        page = PwPage(self.__browser, url)
        self.__pages.append(page)
        return page


@final
class Instrumented(Navigator):
    def __init__(
        self,
        browser: Navigator,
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

    def page(self, url: str) -> Page:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Creating a new page... ")
        page = arana.sync.page.Logged(
            self.__origin.page(url), self.__hours, self.__console
        )
        self.__console.logln("done.")
        return page


@final
class Headed(Navigator):
    def __init__(self, browser: Navigator) -> None:
        self.__origin = browser

    def open(self, *, headless: bool = True) -> None:
        self.__origin.open(headless=False)

    def close(self) -> None:
        self.__origin.close()

    def name(self) -> str:
        return self.__origin.name()

    def page(self, url: str) -> Page:
        return self.__origin.page(url)
