-- Fails if any hour has an impossible renewable share (like the 598% bug in Session 2)
select start_utc, renewable_share
from {{ ref('fct_energy_hourly') }}
where renewable_share < 0 or renewable_share > 1
