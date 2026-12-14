# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from contextlib import suppress
from datetime import datetime, timedelta, timezone
from typing import Any, final

from arana.aio.navigator import Navigator
from arana.aio.response import Response
from arana.aio.rndm import RandomWait
from arana.console import Console, StdConsole


class Content(ABC):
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
    async def refine(self, response: Response) -> dict[str, Any]:
        pass


@final
class ContentText(Content):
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

    async def refine(self, response: Response) -> dict[str, Any]:
        html = response.html()
        text = await html.evaluate("document.body.innerText")
        return {"html": html, "text": text}


@final
class Logged(Content):
    """Asynchronous content that reports its refining.

    +------------------------------------------------------+
    | Writes a timestamped line, in a given timezone, to a |
    | console around the refining of the content it wraps. |
    +------------------------------------------------------+
    """

    def __init__(
        self,
        content: Content,
        hours: int = -3,
        console: Console = StdConsole(),
    ) -> None:
        self.__origin = content
        self.__hours = hours
        self.__console = console

    def url(self) -> str:
        return self.__origin.url()

    async def refine(self, response: Response) -> dict[str, Any]:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Refining '{self.url()}'... ")
        data = await self.__origin.refine(response)
        self.__console.logln("done.")
        return data


@final
class Retried(Content):
    """Asynchronous content that insists on being refined.

    +-------------------------------------------------------------+
    | When refining fails, opens a fresh page of the url in a     |
    | browser after a random wait and refines it again, up to a   |
    | maximum of retries, answering empty data if it never works. |
    +-------------------------------------------------------------+
    """

    def __init__(
        self,
        content: Content,
        browser: Navigator,
        random_wait: RandomWait = RandomWait(2, 3),
        max_retries: int = 10,
    ) -> None:
        self.__origin = content
        self.__browser = browser
        self.__random_wait = random_wait
        self.__max_retries = max_retries

    def url(self) -> str:
        return self.__origin.url()

    async def refine(self, response: Response) -> dict[str, Any]:
        try:
            return await self.__origin.refine(response)
        except Exception:
            for _ in range(self.__max_retries):
                await self.__random_wait.run()
                data = await self.__attempt()
                if data:
                    return data
            return {}

    async def __attempt(self) -> dict[str, Any]:
        success_ok = 200
        with suppress(Exception):
            page = await self.__browser.page(self.__origin.url())
            try:
                response = await page.open()
                if response.status() == success_ok:
                    return await self.__origin.refine(response)
            finally:
                await page.close()
        return {}
