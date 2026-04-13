with source_data as (
    select *
    from {{ source('raw', 'maintenance_events') }}
),
deduplicated as (
    select
        upper(nullif(trim(maintenance_event_id), '')) as maintenance_event_id,
        upper(nullif(trim(vehicle_id), '')) as vehicle_id,
        event_start_ts::timestamp as event_start_ts,
        event_end_ts::timestamp as event_end_ts,
        lower(nullif(trim(maintenance_type), '')) as maintenance_type,
        lower(nullif(trim(severity), '')) as severity,
        lower(nullif(trim(source_system), '')) as source_system,
        ingested_at,
        row_number() over (
            partition by nullif(trim(maintenance_event_id), '')
            order by ingested_at desc
        ) as row_num
    from source_data
)
select
    maintenance_event_id,
    vehicle_id,
    event_start_ts,
    event_end_ts,
    maintenance_type,
    severity,
    source_system,
    extract(epoch from (event_end_ts - event_start_ts)) / 60.0 as event_duration_min,
    ingested_at
from deduplicated
where row_num = 1
  and maintenance_event_id is not null
