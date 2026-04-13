with trip_execution as (
    select *
    from {{ ref('fct_trip_execution') }}
),
dim_route as (
    select *
    from {{ ref('dim_route') }}
),
route_daily as (
    select
        te.service_date,
        te.route_id,
        te.transport_mode,
        te.depot_id,
        count(*) as planned_trip_count,
        sum(
            case
                when te.execution_status = 'completed'
                 and coalesce(abs(te.actual_start_deviation_min), 0) <= 5
                 and coalesce(abs(te.actual_end_deviation_min), 0) <= 10
                 and te.failure_reason_category is null
                    then 1
                else 0
            end
        ) as stable_trip_count,
        sum(
            case
                when te.execution_status <> 'completed'
                  or te.failure_reason_category is not null
                    then 1
                else 0
            end
        ) as disrupted_trip_count,
        sum(
            case
                when te.actual_start_ts is not null
                 and abs(coalesce(te.actual_start_deviation_min, 0)) <= 5
                    then 1
                else 0
            end
        ) as punctual_start_trip_count,
        sum(
            case
                when te.actual_end_ts is not null
                 and abs(coalesce(te.actual_end_deviation_min, 0)) <= 10
                    then 1
                else 0
            end
        ) as punctual_completion_trip_count,
        sum(
            case
                when coalesce(te.actual_start_deviation_min, 0) > 10
                  or coalesce(te.actual_end_deviation_min, 0) > 15
                    then 1
                else 0
            end
        ) as severely_delayed_trip_count,
        sum(case when te.execution_status = 'cancelled' then 1 else 0 end) as cancelled_trip_count,
        sum(case when te.execution_status = 'started_not_completed' then 1 else 0 end) as started_not_completed_trip_count,
        sum(case when te.execution_status = 'dispatched_not_started' then 1 else 0 end) as dispatched_not_started_trip_count,
        count(distinct te.vehicle_id) filter (where te.vehicle_id is not null) as involved_vehicle_count,
        sum(case when te.severe_weather_flag then 1 else 0 end) as severe_weather_trip_count,
        sum(case when te.has_maintenance_overlap then 1 else 0 end) as maintenance_overlap_trip_count,
        round(avg(te.actual_start_deviation_min)::numeric, 2) as avg_actual_start_deviation_min,
        round(avg(te.actual_end_deviation_min)::numeric, 2) as avg_actual_end_deviation_min,
        round(stddev_pop(te.actual_start_deviation_min)::numeric, 2) as stddev_actual_start_deviation_min,
        round(stddev_pop(te.actual_end_deviation_min)::numeric, 2) as stddev_actual_end_deviation_min,
        round(max(te.actual_start_deviation_min)::numeric, 2) as max_actual_start_deviation_min,
        round(max(te.actual_end_deviation_min)::numeric, 2) as max_actual_end_deviation_min
    from trip_execution te
    group by
        te.service_date,
        te.route_id,
        te.transport_mode,
        te.depot_id
)
select
    concat(rd.service_date::text, '_', rd.route_id) as mart_route_stability_daily_id,
    rd.service_date,
    rd.route_id,
    dr.route_name,
    rd.transport_mode,
    rd.depot_id,
    rd.planned_trip_count,
    rd.stable_trip_count,
    rd.disrupted_trip_count,
    rd.punctual_start_trip_count,
    rd.punctual_completion_trip_count,
    rd.severely_delayed_trip_count,
    rd.cancelled_trip_count,
    rd.started_not_completed_trip_count,
    rd.dispatched_not_started_trip_count,
    rd.involved_vehicle_count,
    rd.severe_weather_trip_count,
    rd.maintenance_overlap_trip_count,
    rd.avg_actual_start_deviation_min,
    rd.avg_actual_end_deviation_min,
    rd.stddev_actual_start_deviation_min,
    rd.stddev_actual_end_deviation_min,
    rd.max_actual_start_deviation_min,
    rd.max_actual_end_deviation_min,
    round((rd.stable_trip_count::numeric / nullif(rd.planned_trip_count, 0)) * 100, 2) as route_stability_score_pct,
    round((rd.disrupted_trip_count::numeric / nullif(rd.planned_trip_count, 0)) * 100, 2) as disrupted_trip_share_pct,
    round((rd.severely_delayed_trip_count::numeric / nullif(rd.planned_trip_count, 0)) * 100, 2) as severe_delay_share_pct
from route_daily rd
left join dim_route dr
    on rd.route_id = dr.route_id
