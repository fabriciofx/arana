# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import final

from playwright.async_api import async_playwright

from arana.aio.engine import Engine
from arana.aio.session import PwSession, Session, Traced
from arana.console import Console, StdConsole


class Navigator(ABC):
    """Web browser ready to be launched.

    +---------------------------------------------------------------+
    | A browser that is not running yet: asking it for a session    |
    | launches the browser through the asynchronous Playwright API, |
    | and the session hands out pages.                              |
    +---------------------------------------------------------------+
    """

    @abstractmethod
    async def session(self, *, headless: bool = True) -> Session:
        pass

    @abstractmethod
    def name(self) -> str:
        pass


@final
class Async(Navigator):
    """Browser driven by the asynchronous Playwright API.

    +----------------------------------------------------------+
    | A browser of a given engine, launched by Playwright each |
    | time it is opened, in a new session of its own.          |
    +----------------------------------------------------------+
    """

    def __init__(self, engine: Engine) -> None:
        self.__engine = engine

    async def session(self, *, headless: bool = True) -> Session:
        playwright = await async_playwright().start()
        return PwSession(
            playwright,
            await self.__engine.browser(playwright, headless=headless),
        )

    def name(self) -> str:
        return self.__engine.name()


@final
class Instrumented(Navigator):
    """Browser that reports what it does.

    +--------------------------------------------------------+
    | Writes a timestamped line, in a given timezone, to a   |
    | console when the browser it wraps opens, and hands out |
    | sessions that report their own actions as well.        |
    +--------------------------------------------------------+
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

    async def session(self, *, headless: bool = True) -> Session:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Opening browser {self.name()}... ")
        session = Traced(
            await self.__origin.session(headless=headless),
            self.name(),
            self.__hours,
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

    async def session(self, *, headless: bool = True) -> Session:
        return await self.__origin.session(headless=False)

    def name(self) -> str:
        return self.__origin.name()
