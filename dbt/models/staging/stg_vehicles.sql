with source_data as (
    select *
    from {{ source('raw', 'vehicles') }}
),
deduplicated as (
    select
        nullif(trim(vehicle_id), '') as vehicle_id,
        lower(nullif(trim(transport_mode), '')) as transport_mode,
        upper(nullif(trim(depot_id), '')) as depot_id,
        commissioned_at::date as commissioned_at,
        capacity::integer as capacity,
        lower(nullif(trim(energy_type), '')) as energy_type,
        ingested_at,
        row_number() over (
            partition by nullif(trim(vehicle_id), '')
            order by ingested_at desc
        ) as row_num
    from source_data
)
select
    vehicle_id,
    transport_mode,
    depot_id,
    commissioned_at,
    capacity,
    energy_type,
    ingested_at
from deduplicated
where row_num = 1
  and vehicle_id is not null
