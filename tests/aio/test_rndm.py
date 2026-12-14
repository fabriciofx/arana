# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import time

from arana.aio.rndm import RandomWait


async def test_async_random_wait_sleeps_within_interval() -> None:
    least = 1
    most = 2
    start = time.monotonic()
    async with asyncio.timeout(5):
        await RandomWait(least, most).run()
    elapsed = time.monotonic() - start
    assert least <= elapsed < most + 1, (
        f"RandomWait slept {elapsed} seconds outside of {least}..{most}"
    )


async def test_async_random_wait_does_not_block_event_loop() -> None:
    secs = 1
    start = time.monotonic()
    async with asyncio.timeout(5):
        await asyncio.gather(*(RandomWait(secs, secs).run() for _ in range(7)))
    elapsed = time.monotonic() - start
    assert elapsed < secs * 2, (
        f"RandomWait blocked the event loop for {elapsed} seconds"
    )
