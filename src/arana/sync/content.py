# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from typing import Any, final

from arana.console import Console, StdConsole
from arana.sync.browser import Browser
from arana.sync.response import Response
from arana.sync.rndm import RandomWait


class Content(ABC):
    @abstractmethod
    def url(self) -> str:
        pass

    @abstractmethod
    def refine(self, response: Response) -> dict[str, Any]:
        pass


@final
class ContentText(Content):
    def __init__(self, url: str) -> None:
        self.__url = url

    def url(self) -> str:
        return self.__url

    def refine(self, response: Response) -> dict[str, Any]:
        html = response.html()
        text = html.evaluate("document.body.innerText")
        return {"html": html, "text": text}


@final
class Logged(Content):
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

    def refine(self, response: Response) -> dict[str, Any]:
        zone = timezone(timedelta(hours=self.__hours))
        timestamp = datetime.now(zone).strftime("%H:%M:%S.%f")
        self.__console.log(f"[{timestamp}] Refining '{self.url()}'... ")
        data = self.__origin.refine(response)
        self.__console.logln("done.")
        return data


@final
class Retry(Content):
    def __init__(
        self,
        content: Content,
        browser: Browser,
        random_wait: RandomWait = RandomWait(2, 3),
        max_retries: int = 10,
    ) -> None:
        self.__origin = content
        self.__browser = browser
        self.__random_wait = random_wait
        self.__max_retries = max_retries

    def url(self) -> str:
        return self.__origin.url()

    def refine(self, response: Response) -> dict[str, Any]:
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
