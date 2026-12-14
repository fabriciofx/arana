# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import Any, final

from arana.browser import AsyncBrowser, SyncBrowser
from arana.console import Console, StdConsole
from arana.response import AsyncResponse, SyncResponse
from arana.rndm import AsyncRandomWait, SyncRandomWait


class SyncContent(ABC):
    @abstractmethod
    def url(self) -> str:
        pass

    @abstractmethod
    def refine(self, response: SyncResponse) -> dict[str, Any]:
        pass


@final
class SyncContentText(SyncContent):
    def __init__(self, url: str) -> None:
        self.__url = url

    def url(self) -> str:
        return self.__url

    def refine(self, response: SyncResponse) -> dict[str, Any]:
        html = response.html()
        text = html.evaluate("document.body.innerText")
        return {"html": html, "text": text}


@final
class SyncLogged(SyncContent):
    def __init__(
        self,
        content: SyncContent,
        hours: int = -3,
        console: Console = StdConsole(),
    ) -> None:
        self.__origin = content
        self.__hours = hours
        self.__console = console

    def url(self) -> str:
        return self.__origin.url()

    def refine(self, response: SyncResponse) -> dict[str, Any]:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Refining '{self.url()}'... ")
        data = self.__origin.refine(response)
        self.__console.logln("done.")
        return data


@final
class SyncRetry(SyncContent):
    def __init__(
        self,
        content: SyncContent,
        browser: SyncBrowser,
        random_wait: SyncRandomWait = SyncRandomWait(2, 3),
        max_retries: int = 10,
    ) -> None:
        self.__origin = content
        self.__browser = browser
        self.__random_wait = random_wait
        self.__max_retries = max_retries

    def url(self) -> str:
        return self.__origin.url()

    def refine(self, response: SyncResponse) -> dict[str, Any]:
        data: dict[str, Any] = {}
        status_ok = 200
        try:
            data = self.__origin.refine(response)
        except Exception:
            retries = 1
            while len(data) == 0 and retries <= self.__max_retries:
                self.__random_wait.run()
                try:
                    page = self.__browser.page(self.__origin.url())
                    resp = page.open()
                    if resp.status() == status_ok:
                        data = self.__origin.refine(resp)
                    page.close()
                except Exception:
                    retries += 1
                    continue
                break
        return data


class AsyncContent(ABC):
    """Data extracted from a page without blocking.

    +----------------------------------------------------+
    | The meaningful data of the page at an url, refined |
    | from its response by awaiting the browser.         |
    +----------------------------------------------------+
    """

    @abstractmethod
    def url(self) -> str:
        pass

    @abstractmethod
    async def refine(self, response: AsyncResponse) -> dict[str, Any]:
        pass


@final
class AsyncContentText(AsyncContent):
    """Visible text of a page.

    +-----------------------------------------------------+
    | The text a reader sees in the body of a page, along |
    | with the document it was read from.                 |
    +-----------------------------------------------------+
    """

    def __init__(self, url: str) -> None:
        self.__url = url

    def url(self) -> str:
        return self.__url

    async def refine(self, response: AsyncResponse) -> dict[str, Any]:
        html = response.html()
        text = await html.evaluate("document.body.innerText")
        return {"html": html, "text": text}


@final
class AsyncLogged(AsyncContent):
    """Asynchronous content that reports its refining.

    +------------------------------------------------------+
    | Writes a timestamped line, in a given timezone, to a |
    | console around the refining of the content it wraps. |
    +------------------------------------------------------+
    """

    def __init__(
        self,
        content: AsyncContent,
        hours: int = -3,
        console: Console = StdConsole(),
    ) -> None:
        self.__origin = content
        self.__hours = hours
        self.__console = console

    def url(self) -> str:
        return self.__origin.url()

    async def refine(self, response: AsyncResponse) -> dict[str, Any]:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Refining '{self.url()}'... ")
        data = await self.__origin.refine(response)
        self.__console.logln("done.")
        return data


@final
class AsyncRetry(AsyncContent):
    """Asynchronous content that insists on being refined.

    +-------------------------------------------------------------+
    | When refining fails, opens a fresh page of the url in a     |
    | browser after a random wait and refines it again, up to a   |
    | maximum of retries, answering empty data if it never works. |
    +-------------------------------------------------------------+
    """

    def __init__(
        self,
        content: AsyncContent,
        browser: AsyncBrowser,
        random_wait: AsyncRandomWait = AsyncRandomWait(2, 3),
        max_retries: int = 10,
    ) -> None:
        self.__origin = content
        self.__browser = browser
        self.__random_wait = random_wait
        self.__max_retries = max_retries

    def url(self) -> str:
        return self.__origin.url()

    async def refine(self, response: AsyncResponse) -> dict[str, Any]:
        data: dict[str, Any] = {}
        status_ok = 200
        try:
            data = await self.__origin.refine(response)
        except Exception:
            retries = 1
            while len(data) == 0 and retries <= self.__max_retries:
                await self.__random_wait.run()
                try:
                    page = await self.__browser.page(self.__origin.url())
                    resp = await page.open()
                    if resp.status() == status_ok:
                        data = await self.__origin.refine(resp)
                    await page.close()
                except Exception:
                    retries += 1
                    continue
                break
        return data
