"""Shared pytest fixtures for bi-analyst-skill."""

from __future__ import annotations

from pathlib import Path

import pytest

from scripts.seed_demo_warehouse import build_demo_warehouse


@pytest.fixture(scope="session")
def demo_db_path(tmp_path_factory: pytest.TempPathFactory) -> Path:
    db_file = tmp_path_factory.mktemp("warehouse") / "test_bi.duckdb"
    return build_demo_warehouse(db_file, seed=42)
