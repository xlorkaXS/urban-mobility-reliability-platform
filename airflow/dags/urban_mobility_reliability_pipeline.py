from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

try:  # pragma: no cover - this file is meant to be parsed inside Airflow
    from airflow import DAG
    from airflow.operators.python import PythonOperator
except ImportError:  # pragma: no cover - local repo usage does not require Airflow installed
    DAG = None
    PythonOperator = None


PROJECT_ROOT = Path(__file__).resolve().parents[2]
PIPELINE_SCRIPT = PROJECT_ROOT / "scripts" / "run_pipeline.py"
AIRFLOW_OUTPUT_DIR = "data/generated/airflow_run"


def build_runtime_env() -> dict[str, str]:
    env = os.environ.copy()
    env.setdefault("PGHOST", "127.0.0.1")
    env.setdefault("PGPORT", "55432")
    env.setdefault("PGDATABASE", "urban_mobility")
    env.setdefault("PGUSER", "postgres")
    env.setdefault("PGPASSWORD", "")
    return env


def run_pipeline_step(step: str, extra_args: list[str] | None = None) -> None:
    command = [sys.executable, str(PIPELINE_SCRIPT), step]
    if extra_args:
        command.extend(extra_args)

    subprocess.run(
        command,
        cwd=PROJECT_ROOT,
        env=build_runtime_env(),
        check=True,
    )


if DAG is not None:
    default_args = {
        "owner": "codex",
        "depends_on_past": False,
        "retries": 1,
        "retry_delay": timedelta(minutes=5),
    }

    with DAG(
        dag_id="urban_mobility_reliability_pipeline",
        description="Full refresh of the urban mobility reliability data platform.",
        start_date=datetime(2026, 1, 1),
        schedule=None,
        catchup=False,
        default_args=default_args,
        tags=["data-engineering", "dbt", "urban-mobility"],
    ) as dag:
        generate_synthetic_sources = PythonOperator(
            task_id="generate_synthetic_sources",
            python_callable=run_pipeline_step,
            op_kwargs={
                "step": "generate",
                "extra_args": ["--output-dir", AIRFLOW_OUTPUT_DIR],
            },
        )

        load_raw_layer = PythonOperator(
            task_id="load_raw_layer",
            python_callable=run_pipeline_step,
            op_kwargs={
                "step": "load-raw",
                "extra_args": [
                    "--input-dir",
                    AIRFLOW_OUTPUT_DIR,
                    "--init-schema",
                    "--truncate",
                ],
            },
        )

        run_dbt_models = PythonOperator(
            task_id="run_dbt_models",
            python_callable=run_pipeline_step,
            op_kwargs={"step": "dbt-run"},
        )

        run_dbt_tests = PythonOperator(
            task_id="run_dbt_tests",
            python_callable=run_pipeline_step,
            op_kwargs={"step": "dbt-test"},
        )

        generate_synthetic_sources >> load_raw_layer >> run_dbt_models >> run_dbt_tests
else:  # pragma: no cover - makes the file import-safe outside Airflow
    dag = None
