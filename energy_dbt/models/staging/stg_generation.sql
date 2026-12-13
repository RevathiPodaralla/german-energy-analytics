-- One row per hour: generation by energy source, missing values treated as 0
select
    start_utc,
    coalesce(biomass_mwh, 0)              as biomass_mwh,
    coalesce(hydropower_mwh, 0)           as hydropower_mwh,
    coalesce(wind_offshore_mwh, 0)        as wind_offshore_mwh,
    coalesce(wind_onshore_mwh, 0)         as wind_onshore_mwh,
    coalesce(photovoltaics_mwh, 0)        as solar_mwh,
    coalesce(other_renewable_mwh, 0)      as other_renewable_mwh,
    coalesce(nuclear_mwh, 0)              as nuclear_mwh,
    coalesce(lignite_mwh, 0)              as lignite_mwh,
    coalesce(hard_coal_mwh, 0)            as hard_coal_mwh,
    coalesce(fossil_gas_mwh, 0)           as gas_mwh,
    coalesce(hydro_pumped_storage_mwh, 0) as pumped_storage_mwh,
    coalesce(other_conventional_mwh, 0)   as other_conventional_mwh
from {{ source('smard', 'raw_actual_generation') }}
