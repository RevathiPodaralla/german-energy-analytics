-- One row per hour: electricity demand
select
    start_utc,
    grid_load_mwh,
    residual_load_mwh   -- demand left after wind and solar
from {{ source('smard', 'raw_actual_consumption') }}
