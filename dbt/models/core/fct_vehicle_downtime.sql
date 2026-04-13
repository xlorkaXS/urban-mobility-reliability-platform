select
    maintenance_event_id,
    vehicle_id,
    event_start_ts,
    event_end_ts,
    event_duration_min,
    maintenance_type,
    severity,
    source_system,
    event_start_ts::date as service_date
from {{ ref('stg_maintenance_events') }}
