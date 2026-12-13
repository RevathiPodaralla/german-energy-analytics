-- Main analysis table: one row per hour with generation, demand and price
with generation as (
    select
        *,
        biomass_mwh + hydropower_mwh + wind_offshore_mwh + wind_onshore_mwh
          + solar_mwh + other_renewable_mwh                              as renewable_mwh,
        nuclear_mwh + lignite_mwh + hard_coal_mwh + gas_mwh
          + pumped_storage_mwh + other_conventional_mwh                  as conventional_mwh
    from {{ ref('stg_generation') }}
)

select
    g.start_utc,
    timezone('Europe/Berlin', timezone('UTC', g.start_utc))              as start_local,
    g.solar_mwh,
    g.wind_onshore_mwh + g.wind_offshore_mwh                             as wind_mwh,
    g.renewable_mwh,
    g.conventional_mwh,
    g.renewable_mwh + g.conventional_mwh                                 as total_generation_mwh,
    g.renewable_mwh / nullif(g.renewable_mwh + g.conventional_mwh, 0)    as renewable_share,
    c.grid_load_mwh,
    c.residual_load_mwh,
    p.price_eur_mwh,
    p.price_eur_mwh < 0                                                  as is_negative_price
from generation g
left join {{ ref('stg_consumption') }} c using (start_utc)
left join {{ ref('stg_prices') }} p using (start_utc)
