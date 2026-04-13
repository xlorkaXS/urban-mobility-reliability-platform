with trip_execution as (
    select *
    from {{ ref('fct_trip_execution') }}
),
planned_totals as (
    select
        service_date,
        depot_id,
        transport_mode,
        count(*) as total_planned_trip_count
    from trip_execution
    group by service_date, depot_id, transport_mode
),
failed_or_disrupted_trips as (
    select
        service_date,
        depot_id,
        transport_mode,
        route_id,
        vehicle_id,
        execution_status,
        coalesce(
            failure_reason_category,
            case
                when execution_status <> 'completed' then execution_status
                else null
            end
        ) as issue_reason_category,
        actual_start_deviation_min,
        actual_end_deviation_min,
        severe_weather_flag,
        has_maintenance_overlap
    from trip_execution
    where execution_status <> 'completed'
       or failure_reason_category is not null
),
aggregated as (
    select
        f.service_date,
        f.depot_id,
        f.transport_mode,
        f.issue_reason_category,
        count(*) as affected_trip_count,
        count(distinct f.route_id) as affected_route_count,
        count(distinct f.vehicle_id) filter (where f.vehicle_id is not null) as affected_vehicle_count,
        sum(case when f.execution_status = 'cancelled' then 1 else 0 end) as cancelled_trip_count,
        sum(case when f.execution_status = 'started_not_completed' then 1 else 0 end) as started_not_completed_trip_count,
        sum(case when f.execution_status = 'dispatched_not_started' then 1 else 0 end) as dispatched_not_started_trip_count,
        sum(case when f.execution_status = 'planned_without_events' then 1 else 0 end) as planned_without_events_trip_count,
        sum(case when f.severe_weather_flag then 1 else 0 end) as severe_weather_affected_trip_count,
        sum(case when f.has_maintenance_overlap then 1 else 0 end) as maintenance_overlap_affected_trip_count,
        round(avg(f.actual_start_deviation_min)::numeric, 2) as avg_start_deviation_min,
        round(avg(f.actual_end_deviation_min)::numeric, 2) as avg_end_deviation_min
    from failed_or_disrupted_trips f
    where f.issue_reason_category is not null
    group by
        f.service_date,
        f.depot_id,
        f.transport_mode,
        f.issue_reason_category
)
select
    concat(a.service_date::text, '_', a.depot_id, '_', a.transport_mode, '_', a.issue_reason_category) as mart_trip_failure_reasons_daily_id,
    a.service_date,
    a.depot_id,
    a.transport_mode,
    a.issue_reason_category,
    a.affected_trip_count,
    a.affected_route_count,
    a.affected_vehicle_count,
    a.cancelled_trip_count,
    a.started_not_completed_trip_count,
    a.dispatched_not_started_trip_count,
    a.planned_without_events_trip_count,
    a.severe_weather_affected_trip_count,
    a.maintenance_overlap_affected_trip_count,
    a.avg_start_deviation_min,
    a.avg_end_deviation_min,
    pt.total_planned_trip_count,
    round((a.affected_trip_count::numeric / nullif(pt.total_planned_trip_count, 0)) * 100, 2) as affected_trip_share_pct
from aggregated a
left join planned_totals pt
    on a.service_date = pt.service_date
   and a.depot_id = pt.depot_id
   and a.transport_mode = pt.transport_mode
