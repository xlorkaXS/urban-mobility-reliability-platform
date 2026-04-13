CREATE SCHEMA IF NOT EXISTS raw;

CREATE TABLE IF NOT EXISTS raw.vehicles (
    vehicle_id TEXT,
    transport_mode TEXT,
    depot_id TEXT,
    commissioned_at DATE,
    capacity INTEGER,
    energy_type TEXT,
    ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw.routes (
    route_id TEXT,
    transport_mode TEXT,
    depot_id TEXT,
    route_name TEXT,
    line_length_km NUMERIC(8, 1),
    planned_runtime_min INTEGER,
    ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw.planned_trips (
    planned_trip_id TEXT,
    service_date DATE,
    route_id TEXT,
    transport_mode TEXT,
    depot_id TEXT,
    planned_start_ts TIMESTAMP,
    planned_end_ts TIMESTAMP,
    planned_runtime_min INTEGER,
    planned_distance_km NUMERIC(8, 1),
    ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw.trip_events (
    event_id TEXT,
    planned_trip_id TEXT,
    event_type TEXT,
    event_ts TIMESTAMP,
    vehicle_id TEXT,
    route_id TEXT,
    service_date DATE,
    delay_min INTEGER,
    reason_code TEXT,
    ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw.telemetry_daily (
    vehicle_id TEXT,
    service_date DATE,
    mileage_km NUMERIC(10, 1),
    energy_kwh NUMERIC(10, 1),
    runtime_min INTEGER,
    idle_min INTEGER,
    charging_sessions_count INTEGER,
    ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw.maintenance_events (
    maintenance_event_id TEXT,
    vehicle_id TEXT,
    event_start_ts TIMESTAMP,
    event_end_ts TIMESTAMP,
    maintenance_type TEXT,
    severity TEXT,
    source_system TEXT,
    ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS raw.weather_daily (
    service_date DATE,
    avg_temp_c NUMERIC(4, 1),
    precipitation_mm NUMERIC(6, 1),
    wind_mps NUMERIC(4, 1),
    severe_weather_flag SMALLINT,
    condition_code TEXT,
    ingested_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_raw_planned_trips_service_date
    ON raw.planned_trips (service_date);

CREATE INDEX IF NOT EXISTS idx_raw_trip_events_service_date
    ON raw.trip_events (service_date);

CREATE INDEX IF NOT EXISTS idx_raw_trip_events_planned_trip_id
    ON raw.trip_events (planned_trip_id);

CREATE INDEX IF NOT EXISTS idx_raw_telemetry_daily_vehicle_date
    ON raw.telemetry_daily (vehicle_id, service_date);

CREATE INDEX IF NOT EXISTS idx_raw_maintenance_events_vehicle_id
    ON raw.maintenance_events (vehicle_id);
