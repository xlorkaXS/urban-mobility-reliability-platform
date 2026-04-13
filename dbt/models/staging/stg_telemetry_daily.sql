with source_data as (
    select *
    from {{ source('raw', 'telemetry_daily') }}
),
deduplicated as (
    select
        upper(nullif(trim(vehicle_id), '')) as vehicle_id,
        service_date::date as service_date,
        mileage_km::numeric(10, 1) as mileage_km,
        energy_kwh::numeric(10, 1) as energy_kwh,
        runtime_min::integer as runtime_min,
        idle_min::integer as idle_min,
        charging_sessions_count::integer as charging_sessions_count,
        ingested_at,
        row_number() over (
            partition by nullif(trim(vehicle_id), ''), service_date::date
            order by ingested_at desc
        ) as row_num
    from source_data
)
select
    vehicle_id,
    service_date,
    mileage_km,
    energy_kwh,
    runtime_min,
    idle_min,
    charging_sessions_count,
    ingested_at
from deduplicated
where row_num = 1
  and vehicle_id is not null
