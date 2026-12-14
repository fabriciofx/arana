# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from contextlib import suppress
from datetime import datetime, timedelta, timezone
from typing import final

from browserforge.fingerprints import FingerprintGenerator
from browserforge.injectors.playwright import NewContext
from playwright.sync_api import Browser
from playwright.sync_api import Error as Failure
from playwright.sync_api import TimeoutError as Timeout

from arana.console import Console, StdConsole
from arana.rndm import RandomInt
from arana.sync.html import PwHtml
from arana.sync.response import NotFoundResponse, PwResponse, Response
from arana.sync.rndm import RandomWait


class Page(ABC):
    """Web page.

    +-----------------------------------------------------------+
    | A page of a browser bound to an url, which can be opened, |
    | reloaded, scrolled, paused and closed.                    |
    +-----------------------------------------------------------+
    """

    @abstractmethod
    def url(self) -> str:
        pass

    @abstractmethod
    def open(self) -> Response:
        pass

    @abstractmethod
    def pause(self) -> None:
        pass

    @abstractmethod
    def close(self) -> None:
        pass

    @abstractmethod
    def reload(self) -> Response | None:
        pass

    @abstractmethod
    def scroll(self, random_wait: RandomWait) -> bool:
        pass


@final
class PwPage(Page):
    """Web page backed by the synchronous Playwright API.

    +--------------------------------------------------------+
    | A Playwright page living in its own browser context,   |
    | disguised by a random fingerprint, so closing the page |
    | also discards its cookies and storage.                 |
    +--------------------------------------------------------+
    """

    def __init__(self, browser: Browser, url: str) -> None:
        self.__fingerprints = FingerprintGenerator()
        self.__session = NewContext(
            browser,
            fingerprint=self.__fingerprints.generate(
                browser=("chrome", "firefox", "safari", "edge"),
                os=("windows", "macos", "linux"),
            ),
            ignore_https_errors=True,
        )
        self.__pwpg = self.__session.new_page()
        self.__url = url

    def url(self) -> str:
        return self.__url

    def open(self) -> Response:
        try:
            resp = self.__pwpg.goto(self.__url)
        except Failure:
            with suppress(Timeout):
                self.__pwpg.wait_for_event("load", timeout=1000)
            raise
        if resp is not None:
            return PwResponse(resp.status, PwHtml(self.__pwpg), self.__url)
        return NotFoundResponse(self.__url)

    def pause(self) -> None:
        self.__pwpg.wait_for_event("close", timeout=0)

    def close(self) -> None:
        self.__pwpg.close()
        self.__session.close()

    def reload(self) -> Response | None:
        resp = self.__pwpg.reload()
        if resp is not None:
            return PwResponse(resp.status, PwHtml(self.__pwpg), self.__url)
        return None

    def scroll(self, random_wait: RandomWait) -> bool:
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
class Logged(Page):
    """Page that reports what it does.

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

    def open(self) -> Response:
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

    def reload(self) -> Response | None:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Reloading '{self.url()}'... ")
        response = self.__origin.reload()
        self.__console.logln("done.")
        return response

    def scroll(self, random_wait: RandomWait) -> bool:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Scrolling '{self.url()}'... ")
        state = self.__origin.scroll(random_wait)
        self.__console.logln("done.")
        return state


@final
class Retried(Page):
    """Page that insists on opening.

    +-----------------------------------------------------------+
    | When opening fails, opens the page it wraps again after a |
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

    def open(self) -> Response:
        for attempt in range(self.__max_retries + 1):
            try:
                return self.__origin.open()
            except Exception:
                if attempt < self.__max_retries:
                    self.__random_wait.run()
        return NotFoundResponse(self.url())

    def pause(self) -> None:
        self.__origin.pause()

    def close(self) -> None:
        self.__origin.close()

    def reload(self) -> Response | None:
        return self.__origin.reload()

    def scroll(self, random_wait: RandomWait) -> bool:
        return self.__origin.scroll(random_wait)
