-- Fails if any hour between the first and last timestamp is missing
with expected as (
    select unnest(generate_series(min(start_utc), max(start_utc), interval 1 hour)) as start_utc
    from {{ ref('fct_energy_hourly') }}
)
select e.start_utc
from expected e
left join {{ ref('fct_energy_hourly') }} f using (start_utc)
where f.start_utc is null
