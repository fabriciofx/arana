# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
from abc import ABC, abstractmethod
from typing import final

from browserforge.fingerprints import FingerprintGenerator
from browserforge.injectors.playwright import AsyncNewContext
from playwright.async_api import Browser

from arana.aio.page import Page, PlaywrightPage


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

    def __init__(
        self,
        browser: Browser,
        fingerprints: FingerprintGenerator = FingerprintGenerator(
            browser=("chrome", "firefox", "safari", "edge"),
            os=("windows", "macos", "linux"),
        ),
    ) -> None:
        self.__browser = browser
        self.__fingerprints = fingerprints

    async def page(self, url: str) -> Page:
        context = await AsyncNewContext(
            self.__browser,
            fingerprint=self.__fingerprints.generate(),
            ignore_https_errors=True,
        )
        return PlaywrightPage(context, await context.new_page(), url)
