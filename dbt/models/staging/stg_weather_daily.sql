with source_data as (
    select *
    from {{ source('raw', 'weather_daily') }}
),
deduplicated as (
    select
        service_date::date as service_date,
        avg_temp_c::numeric(4, 1) as avg_temp_c,
        precipitation_mm::numeric(6, 1) as precipitation_mm,
        wind_mps::numeric(4, 1) as wind_mps,
        coalesce(severe_weather_flag, 0)::integer = 1 as severe_weather_flag,
        lower(nullif(trim(condition_code), '')) as condition_code,
        ingested_at,
        row_number() over (
            partition by service_date::date
            order by ingested_at desc
        ) as row_num
    from source_data
)
select
    service_date,
    avg_temp_c,
    precipitation_mm,
    wind_mps,
    severe_weather_flag,
    condition_code,
    ingested_at
from deduplicated
where row_num = 1
  and service_date is not null
