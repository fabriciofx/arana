# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from typing import final

from arana.html import AsyncHtml, AsyncPlainHtml, SyncHtml, SyncPlainHtml


class SyncResponse(ABC):
    @abstractmethod
    def status(self) -> int:
        pass

    @abstractmethod
    def html(self) -> SyncHtml:
        pass

    @abstractmethod
    def url(self) -> str:
        pass


@final
class SyncPwResponse(SyncResponse):
    def __init__(self, status: int, html: SyncHtml, url: str) -> None:
        self.__status = status
        self.__html = html
        self.__url = url

    def status(self) -> int:
        return self.__status

    def html(self) -> SyncHtml:
        return self.__html

    def url(self) -> str:
        return self.__url


@final
class SyncNotFoundResponse(SyncResponse):
    def __init__(self, url: str) -> None:
        self.__url = url

    def status(self) -> int:
        return 404

    def html(self) -> SyncHtml:
        return SyncPlainHtml("<html><body><h1>Not Found</h1></body></html>")

    def url(self) -> str:
        return self.__url


class AsyncResponse(ABC):
    """Answer of a page opened without blocking.

    +--------------------------------------------------------+
    | The HTTP status and the document of a page, which must |
    | be read asynchronously, along with the requested url.  |
    +--------------------------------------------------------+
    """

    @abstractmethod
    def status(self) -> int:
        pass

    @abstractmethod
    def html(self) -> AsyncHtml:
        pass

    @abstractmethod
    def url(self) -> str:
        pass


@final
class AsyncPwResponse(AsyncResponse):
    """Answer received by an asynchronous Playwright page.

    +-----------------------------------------------------+
    | The status a browser received when navigating to an |
    | url, with the live document that came with it.      |
    +-----------------------------------------------------+
    """

    def __init__(self, status: int, html: AsyncHtml, url: str) -> None:
        self.__status = status
        self.__html = html
        self.__url = url

    def status(self) -> int:
        return self.__status

    def html(self) -> AsyncHtml:
        return self.__html

    def url(self) -> str:
        return self.__url


@final
class AsyncNotFoundResponse(AsyncResponse):
    """Answer of a page that could not be reached.

    +-------------------------------------------------------+
    | A 404 answer with a static document, standing for any |
    | navigation that produced no response at all.          |
    +-------------------------------------------------------+
    """

    def __init__(self, url: str) -> None:
        self.__url = url

    def status(self) -> int:
        return 404

    def html(self) -> AsyncHtml:
        return AsyncPlainHtml("<html><body><h1>Not Found</h1></body></html>")

    def url(self) -> str:
        return self.__url
