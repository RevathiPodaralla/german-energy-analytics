-- One row per hour: day-ahead wholesale price for the Germany/Luxembourg zone
select
    start_utc,
    germany_luxembourg_eur_mwh as price_eur_mwh
from {{ source('smard', 'raw_day_ahead_prices') }}
