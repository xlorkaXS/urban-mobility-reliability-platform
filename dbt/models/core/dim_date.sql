with service_dates as (
    select service_date
    from {{ ref('stg_planned_trips') }}

    union

    select service_date
    from {{ ref('stg_weather_daily') }}
)
select
    service_date as date_day,
    extract(year from service_date)::integer as year_number,
    extract(month from service_date)::integer as month_number,
    extract(day from service_date)::integer as day_of_month,
    to_char(service_date, 'IW')::integer as iso_week_number,
    extract(isodow from service_date)::integer as iso_weekday_number,
    case extract(isodow from service_date)::integer
        when 1 then 'monday'
        when 2 then 'tuesday'
        when 3 then 'wednesday'
        when 4 then 'thursday'
        when 5 then 'friday'
        when 6 then 'saturday'
        when 7 then 'sunday'
    end as weekday_name,
    extract(isodow from service_date)::integer in (6, 7) as is_weekend
from service_dates
