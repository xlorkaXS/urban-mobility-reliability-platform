# Pipeline Overview

## Архитектура

```mermaid
flowchart LR
    A["Synthetic sources<br/>vehicles, routes, planned_trips,<br/>trip_events, telemetry, maintenance, weather"]
    B["raw<br/>PostgreSQL raw schema"]
    C["staging<br/>dbt cleaning and normalization"]
    D["core<br/>facts and dimensions"]
    E["marts<br/>ready-to-use data products"]
    F["Airflow / runner<br/>orchestration layer"]
    G["Tests and CI<br/>pytest + dbt tests + GitHub Actions"]

    F --> A
    A --> B
    B --> C
    C --> D
    D --> E
    G --> A
    G --> B
    G --> C
    G --> D
    G --> E
```

## Поток данных

1. Генератор создает синтетические источники, которые имитируют независимые операционные системы транспорта.
2. CSV-файлы загружаются в raw-слой `PostgreSQL` без сложной бизнес-логики.
3. `dbt`-модели приводят данные к нормализованному виду в `staging`.
4. Из `staging` строятся факты и измерения в `core`.
5. Поверх `core` собираются витрины для downstream-аналитики и операционных отчетов.
6. Полный refresh можно запустить через единый runner или через `Airflow` DAG.

## Основные дата-продукты

- `mart_trip_reliability_daily`
- `mart_route_stability_daily`
- `mart_vehicle_availability_daily`
- `mart_trip_failure_reasons_daily`
