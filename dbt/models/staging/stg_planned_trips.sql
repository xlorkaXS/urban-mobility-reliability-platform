with source_data as (
    select *
    from {{ source('raw', 'planned_trips') }}
),
deduplicated as (
    select
        upper(nullif(trim(planned_trip_id), '')) as planned_trip_id,
        service_date::date as service_date,
        upper(nullif(trim(route_id), '')) as route_id,
        lower(nullif(trim(transport_mode), '')) as transport_mode,
        upper(nullif(trim(depot_id), '')) as depot_id,
        planned_start_ts::timestamp as planned_start_ts,
        planned_end_ts::timestamp as planned_end_ts,
        planned_runtime_min::integer as planned_runtime_min,
        planned_distance_km::numeric(8, 1) as planned_distance_km,
        ingested_at,
        row_number() over (
            partition by nullif(trim(planned_trip_id), '')
            order by ingested_at desc
        ) as row_num
    from source_data
)
select
    planned_trip_id,
    service_date,
    route_id,
    transport_mode,
    depot_id,
    planned_start_ts,
    planned_end_ts,
    planned_runtime_min,
    planned_distance_km,
    ingested_at
from deduplicated
where row_num = 1
  and planned_trip_id is not null
