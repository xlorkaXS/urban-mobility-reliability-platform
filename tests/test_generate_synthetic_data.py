from __future__ import annotations

import csv
from datetime import date
from pathlib import Path

from scripts.generate_synthetic_data import generate_dataset


EXPECTED_FILES = {
    "vehicles.csv",
    "routes.csv",
    "planned_trips.csv",
    "trip_events.csv",
    "telemetry_daily.csv",
    "maintenance_events.csv",
    "weather_daily.csv",
}


def read_csv_rows(path: Path) -> list[dict]:
    with open(path, mode="r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def test_generate_dataset_creates_expected_files(tmp_path: Path):
    summary = generate_dataset(tmp_path, date(2026, 2, 1), days=7, seed=17)

    assert set(path.name for path in tmp_path.iterdir()) == EXPECTED_FILES
    assert summary["vehicles"] > 0
    assert summary["planned_trips"] > 0
    assert summary["trip_events"] > 0


def test_generated_trip_events_reference_existing_trips(tmp_path: Path):
    generate_dataset(tmp_path, date(2026, 2, 1), days=5, seed=21)

    planned_trips = read_csv_rows(tmp_path / "planned_trips.csv")
    trip_events = read_csv_rows(tmp_path / "trip_events.csv")

    planned_trip_ids = {row["planned_trip_id"] for row in planned_trips}
    event_trip_ids = {row["planned_trip_id"] for row in trip_events}

    assert event_trip_ids.issubset(planned_trip_ids)


def test_generated_dataset_contains_failures_and_maintenance(tmp_path: Path):
    generate_dataset(tmp_path, date(2026, 2, 1), days=14, seed=42)

    trip_events = read_csv_rows(tmp_path / "trip_events.csv")
    maintenance_events = read_csv_rows(tmp_path / "maintenance_events.csv")
    weather_daily = read_csv_rows(tmp_path / "weather_daily.csv")

    cancelled_events = [row for row in trip_events if row["event_type"] == "trip_cancelled"]
    severe_weather_days = [row for row in weather_daily if row["severe_weather_flag"] == "1"]
    reason_codes = {row["reason_code"] for row in trip_events if row["reason_code"]}

    assert cancelled_events, "Expected at least one cancelled trip in the generated scenario."
    assert maintenance_events, "Expected at least one maintenance event in the generated scenario."
    assert severe_weather_days, "Expected at least one severe weather day in the generated scenario."
    assert "severe_weather" in reason_codes, "Expected severe weather disruptions in the generated scenario."
    assert "no_available_vehicle" in reason_codes, "Expected fleet shortage cases in the generated scenario."
    assert "maintenance_overlap" in reason_codes, "Expected maintenance overlap cases in the generated scenario."
