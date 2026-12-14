# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT

# pyright: reportMissingTypeStubs=none
# pyright: reportUnknownVariableType=none
# pyright: reportUnknownMemberType=none
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import final

from browserforge.fingerprints import FingerprintGenerator
from browserforge.injectors.playwright import AsyncNewContext, NewContext
from playwright.async_api import Browser as AsyncRocket
from playwright.async_api import BrowserContext as AsyncSession
from playwright.async_api import Page as AsyncPwpg
from playwright.sync_api import Browser as Rocket

from arana.console import Console, StdConsole
from arana.html import AsyncPwHtml, SyncPwHtml
from arana.response import (
    AsyncNotFoundResponse,
    AsyncPwResponse,
    AsyncResponse,
    SyncNotFoundResponse,
    SyncPwResponse,
    SyncResponse,
)
from arana.rndm import AsyncRandomWait, RandomInt, SyncRandomWait


class SyncPage(ABC):
    @abstractmethod
    def url(self) -> str:
        pass

    @abstractmethod
    def open(self) -> SyncResponse:
        pass

    @abstractmethod
    def pause(self) -> None:
        pass

    @abstractmethod
    def close(self) -> None:
        pass

    @abstractmethod
    def reload(self) -> SyncResponse | None:
        pass

    @abstractmethod
    def scroll(self, random_wait: SyncRandomWait) -> bool:
        pass


@final
class SyncPwPage(SyncPage):
    def __init__(self, rocket: Rocket, url: str) -> None:
        self.__fingerprints = FingerprintGenerator()
        self.__session = NewContext(
            rocket,
            fingerprint=self.__fingerprints.generate(
                browser=("chrome", "firefox", "safari", "edge"),
                os=("windows", "macos", "linux"),
            ),
            ignore_https_errors=True,
        )
        self.__pwpg = self.__session.new_page()
        # I don't know why need it to allow close() without do a goto() before
        self.__pwpg.emulate_media(color_scheme="dark")
        self.__url = url

    def url(self) -> str:
        return self.__url

    def open(self) -> SyncResponse:
        self.__pwpg.wait_for_load_state()
        resp = self.__pwpg.goto(self.__url)
        if resp is not None:
            return SyncPwResponse(
                resp.status, SyncPwHtml(self.__pwpg), self.__url
            )
        return SyncNotFoundResponse(self.__url)

    def pause(self) -> None:
        self.__pwpg.wait_for_event("close", timeout=0)

    def close(self) -> None:
        self.__pwpg.close()
        self.__session.close()

    def reload(self) -> SyncResponse | None:
        resp = self.__pwpg.reload()
        if resp is not None:
            return SyncPwResponse(
                resp.status, SyncPwHtml(self.__pwpg), self.__url
            )
        return None

    def scroll(self, random_wait: SyncRandomWait) -> bool:
        random_int = RandomInt()
        scroll_height = self.__pwpg.evaluate(
            "window.document.documentElement.scrollHeight"
        )
        pixels = 0
        prev_scroll_height = 0
        while prev_scroll_height < scroll_height:
            while pixels <= scroll_height:
                pixels += random_int.value(200, 600)
                self.__pwpg.evaluate(
                    f"() => window.scrollTo(0, {pixels}, {{ behavior: 'smooth' }})"
                )
                random_wait.run()
            prev_scroll_height = scroll_height
            scroll_height = self.__pwpg.evaluate(
                "window.document.documentElement.scrollHeight"
            )
        return True


@final
class SyncLogged(SyncPage):
    def __init__(
        self,
        page: SyncPage,
        hours: int = -3,
        console: Console = StdConsole(),
    ) -> None:
        self.__origin = page
        self.__hours = hours
        self.__console = console

    def url(self) -> str:
        return self.__origin.url()

    def open(self) -> SyncResponse:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Opening '{self.url()}'... ")
        response = self.__origin.open()
        self.__console.logln("done.")
        return response

    def pause(self) -> None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.logln(f"[{timestamp}] Page paused!")
        self.__origin.pause()

    def close(self) -> None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Closing '{self.url()}'... ")
        self.__origin.close()
        self.__console.logln("done.")

    def reload(self) -> SyncResponse | None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Reloading '{self.url()}'... ")
        response = self.__origin.reload()
        self.__console.logln("done.")
        return response

    def scroll(self, random_wait: SyncRandomWait) -> bool:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Scrolling '{self.url()}'... ")
        state = self.__origin.scroll(random_wait)
        self.__console.logln("done.")
        return state


@final
class SyncRetry(SyncPage):
    def __init__(
        self,
        page: SyncPage,
        random_wait: SyncRandomWait = SyncRandomWait(2, 3),
        max_retries: int = 10,
    ) -> None:
        self.__origin = page
        self.__random_wait = random_wait
        self.__max_retries = max_retries

    def url(self) -> str:
        return self.__origin.url()

    def open(self) -> SyncResponse:
        response: SyncResponse | None
        try:
            response = self.__origin.open()
        except Exception:
            response = None
            retries = 1
            while response is None and retries <= self.__max_retries:
                self.__random_wait.run()
                try:
                    response = self.__origin.reload()
                except Exception:
                    retries += 1
                    continue
                break
        if response is None:
            return SyncNotFoundResponse(self.url())
        return response

    def pause(self) -> None:
        self.__origin.pause()

    def close(self) -> None:
        self.__origin.close()

    def reload(self) -> SyncResponse | None:
        return self.__origin.reload()

    def scroll(self, random_wait: SyncRandomWait) -> bool:
        return self.__origin.scroll(random_wait)


class AsyncPage(ABC):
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
    async def open(self) -> AsyncResponse:
        pass

    @abstractmethod
    async def pause(self) -> None:
        pass

    @abstractmethod
    async def close(self) -> None:
        pass

    @abstractmethod
    async def reload(self) -> AsyncResponse | None:
        pass

    @abstractmethod
    async def scroll(self, random_wait: AsyncRandomWait) -> bool:
        pass


@final
class AsyncPwPage(AsyncPage):
    """Web page backed by the asynchronous Playwright API.

    +---------------------------------------------------------+
    | A Playwright page living in its own browser context, so |
    | closing the page also discards its cookies and storage. |
    +---------------------------------------------------------+
    """

    def __init__(
        self, session: AsyncSession, pwpg: AsyncPwpg, url: str
    ) -> None:
        self.__session = session
        self.__pwpg = pwpg
        self.__url = url

    def url(self) -> str:
        return self.__url

    async def open(self) -> AsyncResponse:
        await self.__pwpg.wait_for_load_state()
        resp = await self.__pwpg.goto(self.__url)
        if resp is not None:
            return AsyncPwResponse(
                resp.status, AsyncPwHtml(self.__pwpg), self.__url
            )
        return AsyncNotFoundResponse(self.__url)

    async def pause(self) -> None:
        await self.__pwpg.wait_for_event("close", timeout=0)

    async def close(self) -> None:
        await self.__pwpg.close()
        await self.__session.close()

    async def reload(self) -> AsyncResponse | None:
        resp = await self.__pwpg.reload()
        if resp is not None:
            return AsyncPwResponse(
                resp.status, AsyncPwHtml(self.__pwpg), self.__url
            )
        return None

    async def scroll(self, random_wait: AsyncRandomWait) -> bool:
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


class AsyncPages(ABC):
    """Source of new asynchronous pages.

    +-------------------------------------------------------+
    | Something able to create a fresh page bound to an url |
    | whenever asked.                                       |
    +-------------------------------------------------------+
    """

    @abstractmethod
    async def page(self, url: str) -> AsyncPage:
        pass


@final
class AsyncFingerprintedPages(AsyncPages):
    """Pages disguised with a random browser fingerprint.

    +-----------------------------------------------------------+
    | Every page lives in its own context, disguised as a real  |
    | desktop browser by a fresh random fingerprint, and trusts |
    | any HTTPS certificate.                                    |
    +-----------------------------------------------------------+
    """

    def __init__(self, rocket: AsyncRocket) -> None:
        self.__rocket = rocket

    async def page(self, url: str) -> AsyncPage:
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
        return AsyncPwPage(session, pwpg, url)


@final
class AsyncLogged(AsyncPage):
    """Asynchronous page that reports what it does.

    +------------------------------------------------------------+
    | Writes a timestamped line, in a given timezone, to a       |
    | console before and after each action of the page it wraps. |
    +------------------------------------------------------------+
    """

    def __init__(
        self,
        page: AsyncPage,
        hours: int = -3,
        console: Console = StdConsole(),
    ) -> None:
        self.__origin = page
        self.__hours = hours
        self.__console = console

    def url(self) -> str:
        return self.__origin.url()

    async def open(self) -> AsyncResponse:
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

    async def reload(self) -> AsyncResponse | None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Reloading '{self.url()}'... ")
        response = await self.__origin.reload()
        self.__console.logln("done.")
        return response

    async def scroll(self, random_wait: AsyncRandomWait) -> bool:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Scrolling '{self.url()}'... ")
        state = await self.__origin.scroll(random_wait)
        self.__console.logln("done.")
        return state


@final
class AsyncRetry(AsyncPage):
    """Asynchronous page that insists on opening.

    +-----------------------------------------------------------+
    | When opening fails, reloads the page it wraps after a     |
    | random wait, up to a maximum of retries, answering 404 if |
    | it never succeeds.                                        |
    +-----------------------------------------------------------+
    """

    def __init__(
        self,
        page: AsyncPage,
        random_wait: AsyncRandomWait = AsyncRandomWait(2, 3),
        max_retries: int = 10,
    ) -> None:
        self.__origin = page
        self.__random_wait = random_wait
        self.__max_retries = max_retries

    def url(self) -> str:
        return self.__origin.url()

    async def open(self) -> AsyncResponse:
        response: AsyncResponse | None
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
            return AsyncNotFoundResponse(self.url())
        return response

    async def pause(self) -> None:
        await self.__origin.pause()

    async def close(self) -> None:
        await self.__origin.close()

    async def reload(self) -> AsyncResponse | None:
        return await self.__origin.reload()

    async def scroll(self, random_wait: AsyncRandomWait) -> bool:
        return await self.__origin.scroll(random_wait)
