with trip_execution as (
    select *
    from {{ ref('fct_trip_execution') }}
),
dim_route as (
    select *
    from {{ ref('dim_route') }}
)
select
    concat(te.service_date::text, '_', te.route_id) as mart_trip_reliability_daily_id,
    te.service_date,
    te.route_id,
    dr.route_name,
    te.transport_mode,
    te.depot_id,
    count(*) as planned_trip_count,
    sum(case when te.execution_status = 'completed' then 1 else 0 end) as completed_trip_count,
    sum(case when te.execution_status = 'cancelled' then 1 else 0 end) as cancelled_trip_count,
    sum(case when te.execution_status = 'started_not_completed' then 1 else 0 end) as started_not_completed_trip_count,
    sum(case when te.execution_status = 'dispatched_not_started' then 1 else 0 end) as dispatched_not_started_trip_count,
    sum(case when te.execution_status = 'planned_without_events' then 1 else 0 end) as planned_without_events_trip_count,
    count(distinct te.vehicle_id) filter (where te.vehicle_id is not null) as involved_vehicle_count,
    round(avg(te.actual_start_deviation_min)::numeric, 2) as avg_actual_start_deviation_min,
    round(avg(te.actual_end_deviation_min)::numeric, 2) as avg_actual_end_deviation_min,
    round((sum(case when te.execution_status = 'completed' then 1 else 0 end)::numeric / nullif(count(*), 0)) * 100, 2) as completion_rate_pct,
    round((sum(case when te.execution_status = 'cancelled' then 1 else 0 end)::numeric / nullif(count(*), 0)) * 100, 2) as cancellation_rate_pct,
    sum(case when te.severe_weather_flag then 1 else 0 end) as severe_weather_trip_count,
    sum(case when te.has_maintenance_overlap then 1 else 0 end) as maintenance_overlap_trip_count,
    sum(case when te.failure_reason_category = 'severe_weather' then 1 else 0 end) as cancelled_due_to_weather_trip_count,
    sum(case when te.failure_reason_category = 'maintenance_overlap' then 1 else 0 end) as affected_by_maintenance_trip_count,
    sum(te.planned_distance_km) as planned_distance_km,
    sum(case when te.is_completed then te.planned_distance_km else 0 end) as completed_distance_km
from trip_execution te
left join dim_route dr
    on te.route_id = dr.route_id
group by
    te.service_date,
    te.route_id,
    dr.route_name,
    te.transport_mode,
    te.depot_id
