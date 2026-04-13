# Urban Mobility Reliability Data Platform

Pet-project в направлении `Data Engineering` про надежность городского наземного транспорта.

Проект решает инфраструктурную задачу: собрать разрозненные операционные данные в единый контур, чтобы downstream-аналитика и операционные команды могли стабильно разбирать расхождения между плановым и фактическим выполнением рейсов.

## Проблема

В транспортных операциях плановые рейсы, фактические события по маршруту, телеметрия, техсобытия и погодные условия обычно живут в разных потоках данных. Пока они не приведены к единой модели, сложно надежно ответить на вопросы:

- где теряется надежность сервиса;
- почему рейс не состоялся или ушел с отклонением;
- как связаны сбои выпуска, техсобытия и погодные факторы;
- какие таблицы можно безопасно отдавать аналитикам и BI.

## Что делает проект

- генерирует синтетические источники операционных данных городского транспорта;
- моделирует реалистичные проблемные сценарии: `severe_weather`, `no_available_vehicle`, `maintenance_overlap`, `pretrip_fault`, `technical_fault`;
- готовит foundation-слой под `raw -> staging -> core -> marts`;
- задает базовую схему `PostgreSQL` и загрузку сырого слоя;
- закладывает структуру под `Airflow`, `dbt`, тесты и CI;
- показывает инженерный DE-подход, а не исследовательскую аналитику.

## Что уже сделано

- зафиксирована предметная область и границы MVP;
- реализован генератор синтетических источников данных;
- добавлены тесты на целостность генератора;
- описана raw-схема для `PostgreSQL`;
- добавлен загрузчик CSV в raw-слой;
- добавлен `dbt`-каркас проекта с `sources`, `staging` и `core` моделями;
- добавлена первая mart-витрина `mart_trip_reliability_daily`;
- добавлена вторая mart-витрина `mart_vehicle_availability_daily`;
- добавлена третья mart-витрина `mart_trip_failure_reasons_daily`;
- добавлена четвертая mart-витрина `mart_route_stability_daily`;
- настроен базовый `GitHub Actions` workflow;
- добавлен orchestration-runner для полного прогона pipeline;
- добавлен `Airflow` DAG для полного refresh-контура.

## Текущий MVP

Источники:

- `vehicles.csv`
- `routes.csv`
- `planned_trips.csv`
- `trip_events.csv`
- `telemetry_daily.csv`
- `maintenance_events.csv`
- `weather_daily.csv`

Планируемые витрины:

- `mart_trip_reliability_daily`
- `mart_route_stability_daily`
- `mart_vehicle_availability_daily`
- `mart_trip_failure_reasons_daily`

## Быстрый старт

Сгенерировать synthetic sources:

```bash
python scripts/generate_synthetic_data.py --output-dir data/generated/sample_run
```

Поднять локальный `PostgreSQL` для проекта:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/start_local_postgres.ps1
```

или короче:

```powershell
powershell -ExecutionPolicy Bypass -File start_db.ps1
```

Прогнать тесты:

```bash
pytest
```

Загрузить generated CSV в raw-слой `PostgreSQL`:

```powershell
powershell -ExecutionPolicy Bypass -File scripts/load_sample_to_local_postgres.ps1
```

Прогнать `dbt`-модели:

```powershell
powershell -ExecutionPolicy Bypass -File run_dbt.ps1
powershell -ExecutionPolicy Bypass -File test_dbt.ps1
```

Прогнать полный refresh-конвейер одной командой:

```powershell
powershell -ExecutionPolicy Bypass -File run_pipeline.ps1 full-run --output-dir data/generated/sample_run
```

Для загрузки используются стандартные переменные окружения `PGHOST`, `PGPORT`, `PGDATABASE`, `PGUSER`, `PGPASSWORD` или строка подключения через `--dsn`.

Локальный инстанс проекта по умолчанию поднимается на `127.0.0.1:55432`, чтобы не конфликтовать с уже существующим `PostgreSQL` на машине.

## Orchestration

Для orchestration-слоя в проекте есть два уровня запуска:

- `scripts/run_pipeline.py` — единый Python-runner для шагов `generate`, `load-raw`, `dbt-run`, `dbt-test`, `full-run`;
- `airflow/dags/urban_mobility_reliability_pipeline.py` — DAG, который использует этот runner как источник истины.

Это позволяет не дублировать логику между ручным запуском и расписанием.

Локальный `Airflow` в этом репозитории не является обязательной зависимостью. На Windows его удобнее запускать через `WSL`, Linux или Docker-среду, а сам проект можно полностью прогонять вручную через `run_pipeline.ps1`.

## Структура проекта

```text
.
|-- .github/workflows/
|-- airflow/
|   `-- dags/
|-- data/
|   |-- raw/
|   `-- generated/
|-- dbt/
|   `-- models/
|       |-- staging/
|       |-- core/
|       `-- marts/
|-- docs/
|   |-- architecture/
|   `-- roadmap.md
|-- scripts/
|-- sql/
|-- tests/
|-- requirements.txt
`-- README.md
```

## Документация

- [Domain model](docs/architecture/domain_model.md)
- [Pipeline overview](docs/architecture/pipeline_overview.md)
- [Roadmap](docs/roadmap.md)
- [Raw schema](sql/raw_schema.sql)
- [Airflow layer](airflow/README.md)

## Что важно

Этот проект не про построение графиков и не про роль аналитика. Его цель — показать, как `Data Engineer` проектирует и готовит надежный контур данных для транспортного домена.
