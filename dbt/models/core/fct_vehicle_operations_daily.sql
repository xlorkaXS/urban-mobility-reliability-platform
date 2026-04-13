with vehicle_calendar as (
    select
        dd.date_day as service_date,
        dv.vehicle_id,
        dv.transport_mode,
        dv.depot_id
    from {{ ref('dim_date') }} dd
    cross join {{ ref('dim_vehicle') }} dv
),
telemetry as (
    select *
    from {{ ref('stg_telemetry_daily') }}
),
trip_activity as (
    select
        vehicle_id,
        service_date,
        count(*) filter (where actual_start_ts is not null) as started_trip_count,
        count(*) filter (where is_completed) as completed_trip_count,
        count(*) filter (where is_cancelled) as cancelled_trip_count
    from {{ ref('fct_trip_execution') }}
    where vehicle_id is not null
    group by vehicle_id, service_date
),
downtime as (
    select
        vehicle_id,
        service_date,
        count(*) as downtime_event_count,
        sum(event_duration_min) as downtime_duration_min,
        max(case when severity = 'high' then 1 else 0 end) = 1 as has_high_severity_downtime
    from {{ ref('fct_vehicle_downtime') }}
    group by vehicle_id, service_date
)
select
    concat(vc.service_date::text, '_', vc.vehicle_id) as vehicle_operation_day_id,
    vc.service_date,
    vc.vehicle_id,
    vc.transport_mode,
    vc.depot_id,
    coalesce(t.mileage_km, 0.0) as mileage_km,
    coalesce(t.energy_kwh, 0.0) as energy_kwh,
    coalesce(t.runtime_min, 0) as runtime_min,
    coalesce(t.idle_min, 0) as idle_min,
    coalesce(t.charging_sessions_count, 0) as charging_sessions_count,
    coalesce(ta.started_trip_count, 0) as started_trip_count,
    coalesce(ta.completed_trip_count, 0) as completed_trip_count,
    coalesce(ta.cancelled_trip_count, 0) as cancelled_trip_count,
    coalesce(d.downtime_event_count, 0) as downtime_event_count,
    coalesce(d.downtime_duration_min, 0.0) as downtime_duration_min,
    coalesce(d.has_high_severity_downtime, false) as has_high_severity_downtime,
    coalesce(t.runtime_min, 0) > 0 as was_active,
    coalesce(d.downtime_event_count, 0) > 0 as has_downtime
from vehicle_calendar vc
left join telemetry t
    on vc.vehicle_id = t.vehicle_id
   and vc.service_date = t.service_date
left join trip_activity ta
    on vc.vehicle_id = ta.vehicle_id
   and vc.service_date = ta.service_date
left join downtime d
    on vc.vehicle_id = d.vehicle_id
   and vc.service_date = d.service_date
