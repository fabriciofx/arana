# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import asyncio
import time

from arana.rndm import AsyncRandomWait, RandomInt


def test_value() -> None:
    start = 0
    end = 10
    random_int = RandomInt()
    value = random_int.value(start, end)
    assert value >= start
    assert value <= end


def test_values() -> None:
    random_int = RandomInt()
    values = random_int.values(1, 10)
    assert sorted(values) == sorted([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])


def test_values_length_1() -> None:
    random_int = RandomInt()
    values = random_int.values(1, 1)
    assert len(values) == 1


def test_values_length_10() -> None:
    size = 10
    random_int = RandomInt()
    values = random_int.values(1, 10)
    assert len(values) == size


async def test_async_random_wait_sleeps_within_interval() -> None:
    least = 1
    most = 2
    start = time.monotonic()
    async with asyncio.timeout(5):
        await AsyncRandomWait(least, most).run()
    elapsed = time.monotonic() - start
    assert least <= elapsed < most + 1, (
        f"AsyncRandomWait slept {elapsed} seconds outside of {least}..{most}"
    )


async def test_async_random_wait_does_not_block_event_loop() -> None:
    secs = 1
    start = time.monotonic()
    async with asyncio.timeout(5):
        await asyncio.gather(
            *(AsyncRandomWait(secs, secs).run() for _ in range(7))
        )
    elapsed = time.monotonic() - start
    assert elapsed < secs * 2, (
        f"AsyncRandomWait blocked the event loop for {elapsed} seconds"
    )
