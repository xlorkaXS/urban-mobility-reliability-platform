from __future__ import annotations

import argparse
import csv
import os
from dataclasses import dataclass
from pathlib import Path

try:
    from psycopg import connect, sql
except ImportError as exc:  # pragma: no cover - handled on runtime
    connect = None
    sql = None
    IMPORT_ERROR = exc
else:
    IMPORT_ERROR = None


@dataclass(frozen=True)
class TableSpec:
    csv_name: str
    table_name: str
    columns: tuple[str, ...]


TABLE_SPECS = (
    TableSpec(
        csv_name="vehicles.csv",
        table_name="vehicles",
        columns=(
            "vehicle_id",
            "transport_mode",
            "depot_id",
            "commissioned_at",
            "capacity",
            "energy_type",
        ),
    ),
    TableSpec(
        csv_name="routes.csv",
        table_name="routes",
        columns=(
            "route_id",
            "transport_mode",
            "depot_id",
            "route_name",
            "line_length_km",
            "planned_runtime_min",
        ),
    ),
    TableSpec(
        csv_name="planned_trips.csv",
        table_name="planned_trips",
        columns=(
            "planned_trip_id",
            "service_date",
            "route_id",
            "transport_mode",
            "depot_id",
            "planned_start_ts",
            "planned_end_ts",
            "planned_runtime_min",
            "planned_distance_km",
        ),
    ),
    TableSpec(
        csv_name="trip_events.csv",
        table_name="trip_events",
        columns=(
            "event_id",
            "planned_trip_id",
            "event_type",
            "event_ts",
            "vehicle_id",
            "route_id",
            "service_date",
            "delay_min",
            "reason_code",
        ),
    ),
    TableSpec(
        csv_name="telemetry_daily.csv",
        table_name="telemetry_daily",
        columns=(
            "vehicle_id",
            "service_date",
            "mileage_km",
            "energy_kwh",
            "runtime_min",
            "idle_min",
            "charging_sessions_count",
        ),
    ),
    TableSpec(
        csv_name="maintenance_events.csv",
        table_name="maintenance_events",
        columns=(
            "maintenance_event_id",
            "vehicle_id",
            "event_start_ts",
            "event_end_ts",
            "maintenance_type",
            "severity",
            "source_system",
        ),
    ),
    TableSpec(
        csv_name="weather_daily.csv",
        table_name="weather_daily",
        columns=(
            "service_date",
            "avg_temp_c",
            "precipitation_mm",
            "wind_mps",
            "severe_weather_flag",
            "condition_code",
        ),
    ),
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Load generated CSV files into the raw schema of PostgreSQL."
    )
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=Path("data/generated/sample_run"),
        help="Directory with generated CSV files.",
    )
    parser.add_argument(
        "--schema-file",
        type=Path,
        default=Path("sql/raw_schema.sql"),
        help="Path to SQL schema bootstrap file.",
    )
    parser.add_argument(
        "--schema",
        default="raw",
        help="Target schema name in PostgreSQL.",
    )
    parser.add_argument(
        "--dsn",
        default="",
        help="Optional PostgreSQL DSN. If omitted, PG* environment variables are used.",
    )
    parser.add_argument(
        "--init-schema",
        action="store_true",
        help="Apply the SQL schema file before loading data.",
    )
    parser.add_argument(
        "--truncate",
        action="store_true",
        help="Truncate target raw tables before loading.",
    )
    return parser.parse_args()


def count_csv_rows(path: Path) -> int:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return sum(1 for _ in csv.DictReader(handle))


def build_connection_kwargs() -> dict[str, str]:
    mapping = {
        "host": "PGHOST",
        "port": "PGPORT",
        "dbname": "PGDATABASE",
        "user": "PGUSER",
        "password": "PGPASSWORD",
    }
    kwargs: dict[str, str] = {}
    for key, env_name in mapping.items():
        value = os.getenv(env_name, "").strip()
        if value:
            kwargs[key] = value
    return kwargs


def require_dependencies() -> None:
    if IMPORT_ERROR is not None:
        raise SystemExit(
            "psycopg is not installed. Install dependencies from requirements.txt first."
        ) from IMPORT_ERROR


def validate_input_dir(input_dir: Path) -> None:
    if not input_dir.exists():
        raise SystemExit(f"Input directory does not exist: {input_dir}")

    missing_files = [spec.csv_name for spec in TABLE_SPECS if not (input_dir / spec.csv_name).exists()]
    if missing_files:
        raise SystemExit(
            "Missing expected CSV files: " + ", ".join(sorted(missing_files))
        )


def apply_schema(connection, schema_file: Path) -> None:
    if not schema_file.exists():
        raise SystemExit(f"Schema file does not exist: {schema_file}")

    sql_text = schema_file.read_text(encoding="utf-8")
    with connection.cursor() as cursor:
        cursor.execute(sql_text)


def truncate_tables(connection, schema_name: str) -> None:
    with connection.cursor() as cursor:
        for spec in reversed(TABLE_SPECS):
            statement = sql.SQL("TRUNCATE TABLE {}.{}").format(
                sql.Identifier(schema_name),
                sql.Identifier(spec.table_name),
            )
            cursor.execute(statement)


def copy_csv_to_table(connection, input_dir: Path, schema_name: str) -> dict[str, int]:
    summary: dict[str, int] = {}

    with connection.cursor() as cursor:
        for spec in TABLE_SPECS:
            csv_path = input_dir / spec.csv_name
            table_name = sql.SQL("{}.{}").format(
                sql.Identifier(schema_name),
                sql.Identifier(spec.table_name),
            )
            columns = sql.SQL(", ").join(sql.Identifier(column) for column in spec.columns)
            copy_statement = sql.SQL(
                "COPY {} ({}) FROM STDIN WITH (FORMAT CSV, HEADER TRUE)"
            ).format(table_name, columns)

            with csv_path.open("r", encoding="utf-8", newline="") as handle:
                with cursor.copy(copy_statement) as copy:
                    while chunk := handle.read(1024 * 1024):
                        copy.write(chunk)

            summary[spec.table_name] = count_csv_rows(csv_path)

    return summary


def open_connection(dsn: str):
    if dsn:
        return connect(dsn)

    kwargs = build_connection_kwargs()
    required_keys = {"dbname", "user"}
    if not required_keys.issubset(kwargs):
        raise SystemExit(
            "Set --dsn or provide PGDATABASE and PGUSER environment variables."
        )
    return connect(**kwargs)


def main() -> None:
    args = parse_args()
    require_dependencies()
    validate_input_dir(args.input_dir)

    with open_connection(args.dsn) as connection:
        if args.init_schema:
            apply_schema(connection, args.schema_file)

        if args.truncate:
            truncate_tables(connection, args.schema)

        summary = copy_csv_to_table(connection, args.input_dir, args.schema)
        connection.commit()

    print("Raw layer load completed:")
    for table_name, row_count in summary.items():
        print(f"- {table_name}: {row_count}")


if __name__ == "__main__":
    main()
