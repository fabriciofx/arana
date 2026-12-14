# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from typing import final

from playwright.sync_api import sync_playwright

from arana.console import Console, StdConsole
from arana.sync.engine import Engine
from arana.sync.pages import FingerprintedPages
from arana.sync.session import PlaywrightSession, Session, Traced
from arana.timestamp import Timestamp, ZonedTimestamp


class Navigator(ABC):
    """Web browser ready to be launched.

    +--------------------------------------------------------------+
    | A browser that is not running yet: asking it for a session   |
    | launches the browser through the synchronous Playwright API, |
    | and the session hands out pages.                             |
    +--------------------------------------------------------------+
    """

    @abstractmethod
    def session(self, *, headless: bool = True) -> Session:
        pass

    @abstractmethod
    def name(self) -> str:
        pass


@final
class Sync(Navigator):
    """Browser driven by the synchronous Playwright API.

    +----------------------------------------------------------+
    | A browser of a given engine, launched by Playwright each |
    | time it is opened, in a new session of its own.          |
    +----------------------------------------------------------+
    """

    def __init__(self, engine: Engine) -> None:
        self.__engine = engine

    def session(self, *, headless: bool = True) -> Session:
        playwright = sync_playwright().start()
        browser = self.__engine.browser(playwright, headless=headless)
        return PlaywrightSession(
            playwright, browser, FingerprintedPages(browser)
        )

    def name(self) -> str:
        return self.__engine.name()


@final
class Instrumented(Navigator):
    """Browser that reports what it does.

    +-----------------------------------------------------------+
    | Writes a line, starting with a given timestamp, to a      |
    | console when the browser it wraps launches, and hands out |
    | sessions that report their own actions as well.           |
    +-----------------------------------------------------------+
    """

    def __init__(
        self,
        browser: Navigator,
        timestamp: Timestamp = ZonedTimestamp(-3),
        console: Console = StdConsole(),
    ) -> None:
        self.__origin = browser
        self.__timestamp = timestamp
        self.__console = console

    def session(self, *, headless: bool = True) -> Session:
        timestamp = self.__timestamp.text()
        self.__console.log(f"[{timestamp}] Opening browser {self.name()}... ")
        session = Traced(
            self.__origin.session(headless=headless),
            self.name(),
            self.__timestamp,
            self.__console,
        )
        self.__console.logln("done.")
        return session

    def name(self) -> str:
        return self.__origin.name()


@final
class Headed(Navigator):
    """Browser with a visible window.

    +----------------------------------------------------------+
    | Always opens the browser it wraps with its window shown, |
    | whatever headless mode is asked for.                     |
    +----------------------------------------------------------+
    """

    def __init__(self, browser: Navigator) -> None:
        self.__origin = browser

    def session(self, *, headless: bool = True) -> Session:
        return self.__origin.session(headless=False)

    def name(self) -> str:
        return self.__origin.name()
