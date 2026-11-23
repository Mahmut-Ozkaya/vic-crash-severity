"""Shared fixtures: build a synthetic dataset and database once per test session."""

from __future__ import annotations

import pytest

from crashrisk.db import build_database
from crashrisk.fake_data import make_fake_data


@pytest.fixture(scope="session")
def raw_dir(tmp_path_factory):
    return make_fake_data(tmp_path_factory.mktemp("raw"), n_crashes=3000, seed=1)


@pytest.fixture(scope="session")
def db_path(raw_dir, tmp_path_factory):
    path = tmp_path_factory.mktemp("db") / "test.duckdb"
    build_database(raw_dir, path, verbose=False)
    return path
