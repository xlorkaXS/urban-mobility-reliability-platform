with source_data as (
    select *
    from {{ source('raw', 'routes') }}
),
deduplicated as (
    select
        upper(nullif(trim(route_id), '')) as route_id,
        lower(nullif(trim(transport_mode), '')) as transport_mode,
        upper(nullif(trim(depot_id), '')) as depot_id,
        nullif(trim(route_name), '') as route_name,
        line_length_km::numeric(8, 1) as line_length_km,
        planned_runtime_min::integer as planned_runtime_min,
        ingested_at,
        row_number() over (
            partition by nullif(trim(route_id), '')
            order by ingested_at desc
        ) as row_num
    from source_data
)
select
    route_id,
    transport_mode,
    depot_id,
    route_name,
    line_length_km,
    planned_runtime_min,
    ingested_at
from deduplicated
where row_num = 1
  and route_id is not null
