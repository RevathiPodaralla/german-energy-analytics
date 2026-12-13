-- Monthly summary for the dashboard
select
    date_trunc('month', start_local)::date               as month,
    round(sum(renewable_mwh) / 1e6, 2)                   as renewable_twh,
    round(sum(conventional_mwh) / 1e6, 2)                as conventional_twh,
    round(sum(solar_mwh) / 1e6, 2)                       as solar_twh,
    round(sum(wind_mwh) / 1e6, 2)                        as wind_twh,
    round(100 * sum(renewable_mwh) / sum(total_generation_mwh), 1) as renewable_share_pct,
    round(avg(price_eur_mwh), 2)                         as avg_price_eur_mwh,
    count(*) filter (where is_negative_price)            as negative_price_hours
from {{ ref('fct_energy_hourly') }}
group by 1
order by 1
