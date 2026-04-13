from __future__ import annotations

from pathlib import Path

from scripts import run_pipeline


def test_resolve_project_path_uses_project_root() -> None:
    resolved = run_pipeline.resolve_project_path(Path("data/generated/sample_run"))
    assert resolved == run_pipeline.PROJECT_ROOT / "data" / "generated" / "sample_run"


def test_build_runtime_env_sets_postgres_defaults(monkeypatch) -> None:
    for env_name in run_pipeline.DEFAULT_PG_ENV:
        monkeypatch.delenv(env_name, raising=False)

    env = run_pipeline.build_runtime_env()

    assert env["PGHOST"] == "127.0.0.1"
    assert env["PGPORT"] == "55432"
    assert env["PGDATABASE"] == "urban_mobility"
    assert env["PGUSER"] == "postgres"
    assert env["PGPASSWORD"] == ""


def test_build_dbt_command_uses_local_project_configuration(monkeypatch, tmp_path: Path) -> None:
    fake_dbt = tmp_path / "dbt.exe"
    fake_dbt.write_text("", encoding="utf-8")
    monkeypatch.setattr(run_pipeline, "resolve_dbt_executable", lambda: fake_dbt)

    command = run_pipeline.build_dbt_command(
        "run",
        select="marts",
        full_refresh=True,
    )

    assert command[:2] == [str(fake_dbt), "run"]
    assert "--project-dir" in command
    assert "--profiles-dir" in command
    assert "--full-refresh" in command
    assert command[-2:] == ["--select", "marts"]
