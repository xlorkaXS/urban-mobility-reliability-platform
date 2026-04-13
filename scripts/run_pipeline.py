from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
from datetime import date
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_OUTPUT_DIR = Path("data/generated/sample_run")
DEFAULT_SCHEMA_FILE = Path("sql/raw_schema.sql")
DEFAULT_DBT_DIR = Path("dbt")
DEFAULT_PG_ENV = {
    "PGHOST": "127.0.0.1",
    "PGPORT": "55432",
    "PGDATABASE": "urban_mobility",
    "PGUSER": "postgres",
    "PGPASSWORD": "",
}

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from scripts.generate_synthetic_data import generate_dataset
from scripts.load_raw_to_postgres import (
    apply_schema,
    copy_csv_to_table,
    open_connection,
    require_dependencies,
    truncate_tables,
    validate_input_dir,
)


def resolve_project_path(path: Path | str) -> Path:
    candidate = Path(path)
    if candidate.is_absolute():
        return candidate
    return PROJECT_ROOT / candidate


def build_runtime_env() -> dict[str, str]:
    env = os.environ.copy()
    for env_name, default_value in DEFAULT_PG_ENV.items():
        env.setdefault(env_name, default_value)
    return env


def apply_runtime_env_defaults() -> None:
    for env_name, default_value in DEFAULT_PG_ENV.items():
        os.environ.setdefault(env_name, default_value)


def print_summary(title: str, summary: dict[str, int]) -> None:
    print(title)
    for name, count in summary.items():
        print(f"- {name}: {count}")


def resolve_dbt_executable() -> Path:
    python_path = Path(sys.executable).resolve()
    candidate_paths = (
        python_path.parent / "Scripts" / "dbt.exe",
        python_path.parent / "dbt.exe",
        python_path.parent / "dbt",
    )
    for candidate in candidate_paths:
        if candidate.exists():
            return candidate

    dbt_on_path = shutil.which("dbt")
    if dbt_on_path:
        return Path(dbt_on_path)

    raise SystemExit(
        "dbt executable was not found. Install dependencies from requirements.txt first."
    )


def build_dbt_command(
    command_name: str,
    select: str | None = None,
    full_refresh: bool = False,
) -> list[str]:
    dbt_executable = resolve_dbt_executable()
    command = [
        str(dbt_executable),
        command_name,
        "--project-dir",
        str(resolve_project_path(DEFAULT_DBT_DIR)),
        "--profiles-dir",
        str(resolve_project_path(DEFAULT_DBT_DIR)),
    ]
    if full_refresh and command_name == "run":
        command.append("--full-refresh")
    if select:
        command.extend(["--select", select])
    return command


def run_subprocess(command: list[str], cwd: Path | None = None) -> None:
    working_dir = cwd or PROJECT_ROOT
    print(f"Running command: {subprocess.list2cmdline(command)}")
    subprocess.run(
        command,
        cwd=working_dir,
        env=build_runtime_env(),
        check=True,
    )


def run_generate(output_dir: Path, start_date: date, days: int, seed: int) -> Path:
    target_dir = resolve_project_path(output_dir)
    summary = generate_dataset(target_dir, start_date, days, seed)
    print_summary("Synthetic data generated:", summary)
    print(f"Output directory: {target_dir}")
    return target_dir


def run_load_raw(
    input_dir: Path,
    schema_file: Path,
    schema: str,
    dsn: str,
    init_schema: bool,
    truncate: bool,
) -> None:
    require_dependencies()
    apply_runtime_env_defaults()

    resolved_input_dir = resolve_project_path(input_dir)
    resolved_schema_file = resolve_project_path(schema_file)
    validate_input_dir(resolved_input_dir)

    with open_connection(dsn) as connection:
        if init_schema:
            apply_schema(connection, resolved_schema_file)
        if truncate:
            truncate_tables(connection, schema)
        summary = copy_csv_to_table(connection, resolved_input_dir, schema)
        connection.commit()

    print_summary("Raw layer load completed:", summary)


def run_dbt(command_name: str, select: str | None = None, full_refresh: bool = False) -> None:
    command = build_dbt_command(command_name, select=select, full_refresh=full_refresh)
    run_subprocess(command)


def run_full_pipeline(
    output_dir: Path,
    start_date: date,
    days: int,
    seed: int,
    schema_file: Path,
    schema: str,
    dsn: str,
    full_refresh: bool,
    skip_dbt_tests: bool,
    select: str | None,
) -> None:
    generated_dir = run_generate(output_dir, start_date, days, seed)
    run_load_raw(
        input_dir=generated_dir,
        schema_file=schema_file,
        schema=schema,
        dsn=dsn,
        init_schema=True,
        truncate=True,
    )
    run_dbt("run", select=select, full_refresh=full_refresh)
    if not skip_dbt_tests:
        run_dbt("test", select=select)


def add_shared_dataset_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory for generated CSV files.",
    )
    parser.add_argument(
        "--start-date",
        type=date.fromisoformat,
        default=date(2026, 2, 1),
        help="Start date in YYYY-MM-DD format.",
    )
    parser.add_argument(
        "--days",
        type=int,
        default=14,
        help="Number of service days to generate.",
    )
    parser.add_argument(
        "--seed",
        type=int,
        default=42,
        help="Random seed for deterministic output.",
    )


def add_shared_load_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument(
        "--input-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Directory with generated CSV files.",
    )
    parser.add_argument(
        "--schema-file",
        type=Path,
        default=DEFAULT_SCHEMA_FILE,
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


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Run individual steps or a full refresh of the urban mobility data pipeline."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    generate_parser = subparsers.add_parser("generate", help="Generate synthetic source CSV files.")
    add_shared_dataset_args(generate_parser)

    load_parser = subparsers.add_parser("load-raw", help="Load generated CSV files into PostgreSQL raw schema.")
    add_shared_load_args(load_parser)
    load_parser.add_argument("--init-schema", action="store_true", help="Apply raw schema before loading.")
    load_parser.add_argument("--truncate", action="store_true", help="Truncate raw tables before loading.")

    dbt_run_parser = subparsers.add_parser("dbt-run", help="Run dbt models.")
    dbt_run_parser.add_argument("--select", default=None, help="Optional dbt selector.")
    dbt_run_parser.add_argument("--full-refresh", action="store_true", help="Run dbt with --full-refresh.")

    dbt_test_parser = subparsers.add_parser("dbt-test", help="Run dbt tests.")
    dbt_test_parser.add_argument("--select", default=None, help="Optional dbt selector.")

    full_run_parser = subparsers.add_parser(
        "full-run",
        help="Generate data, load raw schema, run dbt models and optionally dbt tests.",
    )
    add_shared_dataset_args(full_run_parser)
    full_run_parser.add_argument(
        "--schema-file",
        type=Path,
        default=DEFAULT_SCHEMA_FILE,
        help="Path to SQL schema bootstrap file.",
    )
    full_run_parser.add_argument(
        "--schema",
        default="raw",
        help="Target schema name in PostgreSQL.",
    )
    full_run_parser.add_argument(
        "--dsn",
        default="",
        help="Optional PostgreSQL DSN. If omitted, PG* environment variables are used.",
    )
    full_run_parser.add_argument("--full-refresh", action="store_true", help="Run dbt with --full-refresh.")
    full_run_parser.add_argument(
        "--skip-dbt-tests",
        action="store_true",
        help="Skip dbt tests after dbt run.",
    )
    full_run_parser.add_argument("--select", default=None, help="Optional dbt selector for run/test.")

    return parser


def main() -> None:
    args = build_parser().parse_args()

    if args.command == "generate":
        run_generate(args.output_dir, args.start_date, args.days, args.seed)
        return

    if args.command == "load-raw":
        run_load_raw(
            input_dir=args.input_dir,
            schema_file=args.schema_file,
            schema=args.schema,
            dsn=args.dsn,
            init_schema=args.init_schema,
            truncate=args.truncate,
        )
        return

    if args.command == "dbt-run":
        run_dbt("run", select=args.select, full_refresh=args.full_refresh)
        return

    if args.command == "dbt-test":
        run_dbt("test", select=args.select)
        return

    if args.command == "full-run":
        run_full_pipeline(
            output_dir=args.output_dir,
            start_date=args.start_date,
            days=args.days,
            seed=args.seed,
            schema_file=args.schema_file,
            schema=args.schema,
            dsn=args.dsn,
            full_refresh=args.full_refresh,
            skip_dbt_tests=args.skip_dbt_tests,
            select=args.select,
        )
        return

    raise SystemExit(f"Unsupported command: {args.command}")


if __name__ == "__main__":
    main()
