# SPDX-FileCopyrightText: Copyright (C) 2025-2026 Fabrício Barros Cabral
# SPDX-License-Identifier: MIT
import random
from pathlib import Path
from typing import Any

from arana.config import FakeConfig, FileConfig


def test_fake_config_loads_the_data_it_was_given() -> None:
    data: dict[str, Any] = {"code": 10, "pages": [5, 3, 7, 9, 2, 56, 8, 19]}
    config = FakeConfig(data)
    params = config.load()
    assert params == data


def test_fake_config_keeps_saved_data() -> None:
    config = FakeConfig({})
    config.save({"code": 10, "pages": [5, 3, 7, 9, 2, 56, 8, 19]})
    assert str(config) == "{'code': 10, 'pages': [5, 3, 7, 9, 2, 56, 8, 19]}"


def test_file_config_defaults_to_arana_rc() -> None:
    assert str(FileConfig()) == ".aranarc", (
        "FileConfig does not default to the .aranarc file"
    )


def test_file_config_keeps_saved_data_in_its_file(tmp_path: Path) -> None:
    path = tmp_path / f"{random.randint(1, 99999)}.json"
    data: dict[str, Any] = {"page": random.randint(1, 999), "site": "Teia"}
    FileConfig(path).save(data)
    assert FileConfig(path).load() == data, (
        "FileConfig did not load back the data it saved"
    )
