select
    vehicle_id,
    transport_mode,
    depot_id,
    commissioned_at,
    capacity,
    energy_type
from {{ ref('stg_vehicles') }}
