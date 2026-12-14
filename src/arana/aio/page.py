# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import final

from browserforge.fingerprints import FingerprintGenerator
from browserforge.injectors.playwright import AsyncNewContext
from playwright.async_api import Browser as Rocket
from playwright.async_api import BrowserContext as Session
from playwright.async_api import Page as Pwpg

from arana.aio.html import PwHtml
from arana.aio.response import NotFoundResponse, PwResponse, Response
from arana.aio.rndm import RandomWait
from arana.console import Console, StdConsole
from arana.rndm import RandomInt


class Page(ABC):
    """Web page driven without blocking.

    +-----------------------------------------------------------+
    | A page of a browser bound to an url, whose navigation,    |
    | scrolling and closing are awaited, so many pages can work |
    | at the same time inside one event loop.                   |
    +-----------------------------------------------------------+
    """

    @abstractmethod
    def url(self) -> str:
        pass

    @abstractmethod
    async def open(self) -> Response:
        pass

    @abstractmethod
    async def pause(self) -> None:
        pass

    @abstractmethod
    async def close(self) -> None:
        pass

    @abstractmethod
    async def reload(self) -> Response | None:
        pass

    @abstractmethod
    async def scroll(self, random_wait: RandomWait) -> bool:
        pass


@final
class PwPage(Page):
    """Web page backed by the asynchronous Playwright API.

    +---------------------------------------------------------+
    | A Playwright page living in its own browser context, so |
    | closing the page also discards its cookies and storage. |
    +---------------------------------------------------------+
    """

    def __init__(self, session: Session, pwpg: Pwpg, url: str) -> None:
        self.__session = session
        self.__pwpg = pwpg
        self.__url = url

    def url(self) -> str:
        return self.__url

    async def open(self) -> Response:
        await self.__pwpg.wait_for_load_state()
        resp = await self.__pwpg.goto(self.__url)
        if resp is not None:
            return PwResponse(resp.status, PwHtml(self.__pwpg), self.__url)
        return NotFoundResponse(self.__url)

    async def pause(self) -> None:
        await self.__pwpg.wait_for_event("close", timeout=0)

    async def close(self) -> None:
        await self.__pwpg.close()
        await self.__session.close()

    async def reload(self) -> Response | None:
        resp = await self.__pwpg.reload()
        if resp is not None:
            return PwResponse(resp.status, PwHtml(self.__pwpg), self.__url)
        return None

    async def scroll(self, random_wait: RandomWait) -> bool:
        random_int = RandomInt()
        height = await self.__pwpg.evaluate(
            "window.document.documentElement.scrollHeight"
        )
        pixels = 0
        previous = 0
        while previous < height:
            while pixels <= height:
                pixels += random_int.value(200, 600)
                await self.__pwpg.evaluate(
                    f"() => window.scrollTo(0, {pixels}, {{ behavior: 'smooth' }})"
                )
                await random_wait.run()
            previous = height
            height = await self.__pwpg.evaluate(
                "window.document.documentElement.scrollHeight"
            )
        return True


class Pages(ABC):
    """Source of new asynchronous pages.

    +-------------------------------------------------------+
    | Something able to create a fresh page bound to an url |
    | whenever asked.                                       |
    +-------------------------------------------------------+
    """

    @abstractmethod
    async def page(self, url: str) -> Page:
        pass


@final
class FingerprintedPages(Pages):
    """Pages disguised with a random browser fingerprint.

    +-----------------------------------------------------------+
    | Every page lives in its own context, disguised as a real  |
    | desktop browser by a fresh random fingerprint, and trusts |
    | any HTTPS certificate.                                    |
    +-----------------------------------------------------------+
    """

    def __init__(self, rocket: Rocket) -> None:
        self.__rocket = rocket

    async def page(self, url: str) -> Page:
        session = await AsyncNewContext(
            self.__rocket,
            fingerprint=FingerprintGenerator().generate(
                browser=("chrome", "firefox", "safari", "edge"),
                os=("windows", "macos", "linux"),
            ),
            ignore_https_errors=True,
        )
        pwpg = await session.new_page()
        await pwpg.emulate_media(color_scheme="dark")
        return PwPage(session, pwpg, url)


@final
class Logged(Page):
    """Asynchronous page that reports what it does.

    +------------------------------------------------------------+
    | Writes a timestamped line, in a given timezone, to a       |
    | console before and after each action of the page it wraps. |
    +------------------------------------------------------------+
    """

    def __init__(
        self,
        page: Page,
        hours: int = -3,
        console: Console = StdConsole(),
    ) -> None:
        self.__origin = page
        self.__hours = hours
        self.__console = console

    def url(self) -> str:
        return self.__origin.url()

    async def open(self) -> Response:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Opening '{self.url()}'... ")
        response = await self.__origin.open()
        self.__console.logln("done.")
        return response

    async def pause(self) -> None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.logln(f"[{timestamp}] Page paused!")
        await self.__origin.pause()

    async def close(self) -> None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Closing '{self.url()}'... ")
        await self.__origin.close()
        self.__console.logln("done.")

    async def reload(self) -> Response | None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Reloading '{self.url()}'... ")
        response = await self.__origin.reload()
        self.__console.logln("done.")
        return response

    async def scroll(self, random_wait: RandomWait) -> bool:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Scrolling '{self.url()}'... ")
        state = await self.__origin.scroll(random_wait)
        self.__console.logln("done.")
        return state


@final
class Retry(Page):
    """Asynchronous page that insists on opening.

    +-----------------------------------------------------------+
    | When opening fails, reloads the page it wraps after a     |
    | random wait, up to a maximum of retries, answering 404 if |
    | it never succeeds.                                        |
    +-----------------------------------------------------------+
    """

    def __init__(
        self,
        page: Page,
        random_wait: RandomWait = RandomWait(2, 3),
        max_retries: int = 10,
    ) -> None:
        self.__origin = page
        self.__random_wait = random_wait
        self.__max_retries = max_retries

    def url(self) -> str:
        return self.__origin.url()

    async def open(self) -> Response:
        response: Response | None
        try:
            response = await self.__origin.open()
        except Exception:
            response = None
            retries = 1
            while response is None and retries <= self.__max_retries:
                await self.__random_wait.run()
                try:
                    response = await self.__origin.reload()
                except Exception:
                    retries += 1
                    continue
                break
        if response is None:
            return NotFoundResponse(self.url())
        return response

    async def pause(self) -> None:
        await self.__origin.pause()

    async def close(self) -> None:
        await self.__origin.close()

    async def reload(self) -> Response | None:
        return await self.__origin.reload()

    async def scroll(self, random_wait: RandomWait) -> bool:
        return await self.__origin.scroll(random_wait)
