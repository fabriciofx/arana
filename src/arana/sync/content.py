# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from contextlib import suppress
from datetime import datetime, timedelta, timezone
from typing import Any, final

from arana.console import Console, StdConsole
from arana.sync.navigator import Navigator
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
class Retried(Content):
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

    def refine(self, response: Response) -> dict[str, Any]:
        try:
            return self.__origin.refine(response)
        except Exception:
            for _ in range(self.__max_retries):
                self.__random_wait.run()
                data = self.__attempt()
                if data:
                    return data
            return {}

    def __attempt(self) -> dict[str, Any]:
        success_ok = 200
        with suppress(Exception):
            page = self.__browser.page(self.__origin.url())
            try:
                response = page.open()
                if response.status() == success_ok:
                    return self.__origin.refine(response)
            finally:
                page.close()
        return {}
