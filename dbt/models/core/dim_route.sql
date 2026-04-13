select
    route_id,
    transport_mode,
    depot_id,
    route_name,
    line_length_km,
    planned_runtime_min
from {{ ref('stg_routes') }}
