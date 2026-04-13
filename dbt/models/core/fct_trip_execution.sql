with planned_trips as (
    select *
    from {{ ref('stg_planned_trips') }}
),
trip_events as (
    select *
    from {{ ref('stg_trip_events') }}
),
weather as (
    select *
    from {{ ref('stg_weather_daily') }}
),
maintenance as (
    select *
    from {{ ref('stg_maintenance_events') }}
),
event_rollup as (
    select
        planned_trip_id,
        max(vehicle_id) as vehicle_id,
        min(case when event_type = 'vehicle_dispatched' then event_ts end) as dispatched_ts,
        min(case when event_type = 'trip_started' then event_ts end) as actual_start_ts,
        min(case when event_type = 'trip_completed' then event_ts end) as actual_end_ts,
        max(case when event_type = 'trip_started' then delay_min end) as start_delay_min,
        max(case when event_type = 'trip_completed' then delay_min end) as completion_delay_min,
        max(case when event_type = 'trip_cancelled' then reason_code end) as cancellation_reason_code,
        max(case when event_type <> 'trip_cancelled' then reason_code end) as disruption_reason_code,
        max(case when event_type = 'trip_cancelled' then 1 else 0 end) as is_cancelled,
        max(case when event_type = 'trip_completed' then 1 else 0 end) as is_completed
    from trip_events
    group by planned_trip_id
),
trip_base as (
    select
        pt.planned_trip_id,
        pt.service_date,
        pt.route_id,
        pt.transport_mode,
        pt.depot_id,
        er.vehicle_id,
        pt.planned_start_ts,
        pt.planned_end_ts,
        pt.planned_runtime_min,
        pt.planned_distance_km,
        er.dispatched_ts,
        er.actual_start_ts,
        er.actual_end_ts,
        er.start_delay_min,
        er.completion_delay_min,
        coalesce(er.is_cancelled, 0) = 1 as is_cancelled,
        coalesce(er.is_completed, 0) = 1 as is_completed,
        er.cancellation_reason_code,
        er.disruption_reason_code
    from planned_trips pt
    left join event_rollup er
        on pt.planned_trip_id = er.planned_trip_id
),
maintenance_overlap as (
    select
        tb.planned_trip_id,
        count(m.maintenance_event_id) as overlapping_maintenance_events
    from trip_base tb
    left join maintenance m
        on tb.vehicle_id = m.vehicle_id
       and m.event_start_ts < coalesce(tb.actual_end_ts, tb.planned_end_ts)
       and m.event_end_ts > coalesce(tb.actual_start_ts, tb.planned_start_ts)
    group by tb.planned_trip_id
)
select
    tb.planned_trip_id,
    tb.service_date,
    tb.route_id,
    tb.transport_mode,
    tb.depot_id,
    tb.vehicle_id,
    tb.planned_start_ts,
    tb.planned_end_ts,
    tb.planned_runtime_min,
    tb.planned_distance_km,
    tb.dispatched_ts,
    tb.actual_start_ts,
    tb.actual_end_ts,
    tb.start_delay_min,
    tb.completion_delay_min,
    tb.is_cancelled,
    tb.is_completed,
    case
        when tb.is_cancelled then 'cancelled'
        when tb.is_completed then 'completed'
        when tb.actual_start_ts is not null then 'started_not_completed'
        when tb.dispatched_ts is not null then 'dispatched_not_started'
        else 'planned_without_events'
    end as execution_status,
    tb.cancellation_reason_code,
    w.severe_weather_flag,
    w.condition_code as weather_condition_code,
    coalesce(mo.overlapping_maintenance_events, 0) as overlapping_maintenance_events,
    coalesce(mo.overlapping_maintenance_events, 0) > 0 as has_maintenance_overlap,
    case
        when tb.actual_start_ts is not null
            then extract(epoch from (tb.actual_start_ts - tb.planned_start_ts)) / 60.0
    end as actual_start_deviation_min,
    case
        when tb.actual_end_ts is not null
            then extract(epoch from (tb.actual_end_ts - tb.planned_end_ts)) / 60.0
    end as actual_end_deviation_min,
    case
        when tb.is_cancelled and tb.cancellation_reason_code is not null then tb.cancellation_reason_code
        when not tb.is_completed and tb.disruption_reason_code is not null then tb.disruption_reason_code
        when tb.is_cancelled and w.severe_weather_flag then 'severe_weather'
        when coalesce(mo.overlapping_maintenance_events, 0) > 0 and not tb.is_completed then 'maintenance_overlap'
        else null
    end as failure_reason_category
from trip_base tb
left join weather w
    on tb.service_date = w.service_date
left join maintenance_overlap mo
    on tb.planned_trip_id = mo.planned_trip_id
