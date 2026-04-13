from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

import pytest

from scripts.generate_synthetic_data import generate_dataset
from scripts.load_raw_to_postgres import (
    build_connection_kwargs,
    count_csv_rows,
    validate_input_dir,
)


def test_validate_input_dir_accepts_complete_generated_dataset(tmp_path: Path):
    generate_dataset(tmp_path, date(2026, 2, 1), days=3, seed=11)

    validate_input_dir(tmp_path)


def test_validate_input_dir_raises_on_missing_files(tmp_path: Path):
    with pytest.raises(SystemExit, match="Missing expected CSV files"):
        validate_input_dir(tmp_path)


def test_build_connection_kwargs_reads_pg_env(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setenv("PGHOST", "localhost")
    monkeypatch.setenv("PGPORT", "5432")
    monkeypatch.setenv("PGDATABASE", "mobility")
    monkeypatch.setenv("PGUSER", "de_user")
    monkeypatch.setenv("PGPASSWORD", "secret")

    kwargs = build_connection_kwargs()

    assert kwargs == {
        "host": "localhost",
        "port": "5432",
        "dbname": "mobility",
        "user": "de_user",
        "password": "secret",
    }


def test_count_csv_rows_counts_only_data_rows(tmp_path: Path):
    csv_path = tmp_path / "sample.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["id", "value"])
        writer.writeheader()
        writer.writerow({"id": 1, "value": "a"})
        writer.writerow({"id": 2, "value": "b"})

    assert count_csv_rows(csv_path) == 2
