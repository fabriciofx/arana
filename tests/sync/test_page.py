# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import itertools
import random
import re
import threading
from datetime import datetime, timedelta, timezone

from fake_https_server.request import ContentGet, Fail, FileContentGet
from fake_https_server.retries import SyncRetries
from fake_https_server.server import Daemon, FakeHttpsServer

import arana.sync.browser
import arana.sync.page
from arana.console import FakeConsole
from arana.sync.browser import Chromium
from arana.sync.rndm import RandomWait


def test_url() -> None:
    url = "https://www.example.com"
    browser = Chromium()
    browser.open()
    page = browser.page(url)
    assert page.url() == url
    browser.close()


def test_not_open() -> None:
    browser = Chromium()
    browser.open()
    page = browser.page("https://www.example.com")
    page.close()
    browser.close()


def test_scroll() -> None:
    success_ok = 200
    server = Daemon(
        FakeHttpsServer(
            FileContentGet(
                "tests/contents/galpoes-depositos-armazens-alugar-sp.html"
            )
        )
    )
    browser = Chromium()
    browser.open()
    server.start()
    url = (
        f"https://localhost:{server.port()}/aluguel/galpao-deposito-armazem/sp/"
    )
    page = browser.page(url)
    response = page.open()
    done = page.scroll(RandomWait(0, 0))
    assert response.status() == success_ok
    assert done
    page.close()
    browser.close()
    server.stop()


def test_logged() -> None:
    server = Daemon(
        FakeHttpsServer(
            FileContentGet("tests/contents/armazem-arpoador-sp.html"),
        )
    )
    console = FakeConsole()
    browser = Chromium()
    browser.open()
    server.start()
    port = server.port()
    url = (
        f"https://localhost:{port}/imovel/aluguel-galpao-deposito"
        f"-armazem-com-cozinha-jardim-arpoador-zona-oeste-zona-oeste"
        f"-sao-paulo-sp-250m2-id-2743779110/"
    )
    page = arana.sync.page.Logged(browser.page(url), console=console)
    page.open()
    page.close()
    browser.close()
    server.stop()
    assert re.search(
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Opening "
        f"'https://localhost:{port}/imovel/aluguel-galpao-deposito-armazem-com-"
        r"cozinha-jardim-arpoador-zona-oeste-zona-oeste-sao-paulo-sp-250m2-id-"
        r"2743779110/'... done.\n"
        r"\[[0-9]{2}:[0-9]{2}:[0-9]{2}\.[0-9]{6}] Closing "
        f"'https://localhost:{port}/imovel/aluguel-galpao-deposito-armazem-com-"
        r"cozinha-jardim-arpoador-zona-oeste-zona-oeste-sao-paulo-sp-250m2-id-"
        r"2743779110/'... done.\n",
        console.stderr(),
    )


def test_retry() -> None:
    success_ok = 200
    retries = 1
    msg = "Retry Page Test!"
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet(msg),
                SyncRetries(retries, itertools.count(), threading.Lock()),
            )
        )
    )
    browser = Chromium()
    browser.open()
    server.start()
    url = f"https://localhost:{server.port()}/index.html"
    page = arana.sync.page.Retry(browser.page(url))
    response = page.open()
    assert response.status() == success_ok
    assert (
        response.html().content()
        == f"<html><head></head><body>{msg}</body></html>"
    )
    page.close()
    browser.close()
    server.stop()


def test_retry_logged() -> None:
    success_ok = 200
    retries = 1
    msg = "Retry Page Test!"
    server = Daemon(
        FakeHttpsServer(
            Fail(
                ContentGet(msg),
                SyncRetries(retries, itertools.count(), threading.Lock()),
            )
        )
    )
    browser = arana.sync.browser.Logged(Chromium())
    browser.open()
    server.start()
    url = f"https://localhost:{server.port()}/index.html"
    page = arana.sync.page.Retry(browser.page(url))
    response = page.open()
    assert response.status() == success_ok
    assert (
        response.html().content()
        == f"<html><head></head><body>{msg}</body></html>"
    )
    page.close()
    browser.close()
    server.stop()


def test_logs_timestamp_in_custom_timezone() -> None:
    default = -3
    hours = random.choice([hour for hour in range(-12, 15) if hour != default])
    zone = timezone(timedelta(hours=hours))
    console = FakeConsole()
    browser = Chromium()
    browser.open()
    page = arana.sync.page.Logged(
        browser.page("https://www.example.com"), hours, console
    )
    before = datetime.now(zone).strftime("%H")
    page.close()
    after = datetime.now(zone).strftime("%H")
    browser.close()
    assert re.match(rf"\[({before}|{after}):", console.stderr()), (
        f"Logged page ignored the {hours} hours timezone offset"
    )
