with source_data as (
    select *
    from {{ source('raw', 'trip_events') }}
),
deduplicated as (
    select
        upper(nullif(trim(event_id), '')) as event_id,
        upper(nullif(trim(planned_trip_id), '')) as planned_trip_id,
        lower(nullif(trim(event_type), '')) as event_type,
        event_ts::timestamp as event_ts,
        upper(nullif(trim(vehicle_id), '')) as vehicle_id,
        upper(nullif(trim(route_id), '')) as route_id,
        service_date::date as service_date,
        delay_min::integer as delay_min,
        lower(nullif(trim(reason_code), '')) as reason_code,
        ingested_at,
        row_number() over (
            partition by nullif(trim(event_id), '')
            order by ingested_at desc
        ) as row_num
    from source_data
)
select
    event_id,
    planned_trip_id,
    event_type,
    event_ts,
    vehicle_id,
    route_id,
    service_date,
    delay_min,
    reason_code,
    ingested_at
from deduplicated
where row_num = 1
  and event_id is not null
