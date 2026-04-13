with vehicle_operations as (
    select *
    from {{ ref('fct_vehicle_operations_daily') }}
)
select
    concat(vo.service_date::text, '_', vo.depot_id, '_', vo.transport_mode) as mart_vehicle_availability_daily_id,
    vo.service_date,
    vo.depot_id,
    vo.transport_mode,
    count(*) as total_vehicle_count,
    sum(case when vo.was_active then 1 else 0 end) as active_vehicle_count,
    sum(case when not vo.was_active then 1 else 0 end) as inactive_vehicle_count,
    sum(case when vo.has_downtime then 1 else 0 end) as vehicles_with_downtime_count,
    sum(case when vo.has_high_severity_downtime then 1 else 0 end) as vehicles_with_high_severity_downtime_count,
    sum(case when vo.started_trip_count > 0 then 1 else 0 end) as vehicles_with_started_trip_count,
    sum(case when vo.completed_trip_count > 0 then 1 else 0 end) as vehicles_with_completed_trip_count,
    sum(vo.started_trip_count) as total_started_trip_count,
    sum(vo.completed_trip_count) as total_completed_trip_count,
    sum(vo.cancelled_trip_count) as total_cancelled_trip_count,
    sum(vo.downtime_event_count) as total_downtime_event_count,
    round(sum(vo.downtime_duration_min)::numeric, 2) as total_downtime_duration_min,
    round(sum(vo.mileage_km)::numeric, 1) as total_mileage_km,
    round(sum(vo.energy_kwh)::numeric, 1) as total_energy_kwh,
    round((avg(vo.runtime_min) filter (where vo.was_active))::numeric, 2) as avg_runtime_min_active_vehicle,
    round((avg(vo.idle_min) filter (where vo.was_active))::numeric, 2) as avg_idle_min_active_vehicle,
    round((avg(vo.charging_sessions_count) filter (where vo.was_active and vo.transport_mode = 'electric_bus'))::numeric, 2) as avg_charging_sessions_active_vehicle,
    round((sum(case when vo.was_active then 1 else 0 end)::numeric / nullif(count(*), 0)) * 100, 2) as utilization_rate_pct,
    round((sum(case when vo.has_downtime then 1 else 0 end)::numeric / nullif(count(*), 0)) * 100, 2) as downtime_affected_rate_pct
from vehicle_operations vo
group by
    vo.service_date,
    vo.depot_id,
    vo.transport_mode
