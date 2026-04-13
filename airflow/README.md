# Airflow Layer

В этой папке находится orchestration-слой проекта.

Сейчас здесь уже есть DAG полного refresh-контура:

- генерация synthetic sources;
- загрузка raw-слоя в `PostgreSQL`;
- запуск `dbt`-моделей;
- запуск `dbt tests`.

Главный принцип слоя: `Airflow` не содержит бизнес-логику трансформаций и загрузки, а только оркестрирует шаги через единый runner [scripts/run_pipeline.py](../scripts/run_pipeline.py).

Текущий DAG:

- [urban_mobility_reliability_pipeline.py](dags/urban_mobility_reliability_pipeline.py)

Что важно:

- для ручного локального запуска `Airflow` не обязателен;
- основной сценарий разработки и отладки можно выполнять через `run_pipeline.ps1`;
- для полноценного запуска `Airflow` предпочтительна Linux-, WSL- или Docker-среда, а не нативный Windows runtime.
