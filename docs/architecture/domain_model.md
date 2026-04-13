# Domain Model And MVP Scope

## Цель проекта

Построить демонстрационную data platform для темы надежности городского наземного транспорта:

- соединить план рейсов и фактические события;
- учесть техсобытия и погодные факторы;
- подготовить основу для downstream-аналитики;
- показать `Data Engineering`-контур, а не аналитику ради аналитики.

## Источники данных

### `vehicles`

Реестр подвижного состава.

Поля:

- `vehicle_id`
- `transport_mode`
- `depot_id`
- `commissioned_at`
- `capacity`
- `energy_type`

### `routes`

Справочник маршрутов.

Поля:

- `route_id`
- `transport_mode`
- `depot_id`
- `route_name`
- `line_length_km`
- `planned_runtime_min`

### `planned_trips`

Плановые рейсы на транспортный день.

Поля:

- `planned_trip_id`
- `service_date`
- `route_id`
- `transport_mode`
- `depot_id`
- `planned_start_ts`
- `planned_end_ts`
- `planned_distance_km`

### `trip_events`

Фактические события по рейсам.

Поля:

- `event_id`
- `planned_trip_id`
- `event_type`
- `event_ts`
- `vehicle_id`
- `route_id`
- `service_date`
- `delay_min`
- `reason_code`

### `telemetry_daily`

Суточные агрегаты телеметрии по транспортному средству.

Поля:

- `vehicle_id`
- `service_date`
- `mileage_km`
- `energy_kwh`
- `runtime_min`
- `idle_min`
- `charging_sessions_count`

### `maintenance_events`

События ремонта и внеплановых простоев.

Поля:

- `maintenance_event_id`
- `vehicle_id`
- `event_start_ts`
- `event_end_ts`
- `maintenance_type`
- `severity`
- `source_system`

### `weather_daily`

Погодные условия транспортного дня.

Поля:

- `service_date`
- `avg_temp_c`
- `precipitation_mm`
- `wind_mps`
- `severe_weather_flag`
- `condition_code`

## Целевые слои

### `raw`

Сырые таблицы, близкие к источнику.

### `staging`

Нормализация, очистка, приведение типов, дедупликация.

### `core`

Нормализованные сущности и факты:

- `dim_vehicle`
- `dim_route`
- `dim_date`
- `fct_trip_execution`
- `fct_vehicle_downtime`
- `fct_vehicle_operations_daily`

### `marts`

Готовые дата-продукты:

- `mart_trip_reliability_daily`
- `mart_route_stability_daily`
- `mart_vehicle_availability_daily`
- `mart_trip_failure_reasons_daily`

`mart_route_stability_daily` фиксирует устойчивость маршрута за день: долю стабильных рейсов, уровень сбоев, сильные отклонения по таймингу и итоговый `route_stability_score_pct`.

## Границы MVP

В первой версии проект:

- не использует streaming;
- не использует ML;
- не делает BI-дашборд;
- не строит сложную бизнес-аналитику;
- фокусируется на надежной подготовке данных и воспроизводимом пайплайне.
