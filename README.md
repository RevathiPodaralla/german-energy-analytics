# German Electricity Market Analytics

An end-to-end analytics pipeline on **two years of hourly German electricity data (2024–2025, 17,544 hours)**: Python ingestion → DuckDB warehouse → dbt models with automated data-quality tests → interactive Streamlit dashboard.

**Key finding:** hours with more than 90% renewable generation had an *average price below zero*, while hours with only 10–20% renewables averaged over €200/MWh.

![Dashboard overview](images/dashboard_overview.png)

## Questions answered

1. How large is the renewable share of German electricity generation, and how does it change across the year?
2. How does the renewable share of an hour affect the wholesale price?
3. When during the day are prices lowest and highest, and how does that differ between summer and winter?
4. How often are electricity prices negative, and when?

## Findings

| Metric | 2024 | 2025 |
|---|---|---|
| Renewable share of generation | 58.5% | 58.9% |
| Average day-ahead price | 78.5 €/MWh | 89.3 €/MWh |
| Hours with negative prices | 457 | 573 |

- **More renewables, lower prices.** The average price falls steadily with the renewable share of the hour: from over €200/MWh at 10–20% renewables to below zero above 90%.
- **The solar price dip.** On summer days, prices bottom out at around €15/MWh at 14:00 and peak at around €150/MWh at 20:00, after sunset. Winter shows two peaks instead, in the morning and late afternoon.
- **Negative prices are rising.** Negative-price hours grew from 457 in 2024 to 573 in 2025, concentrated in spring and summer, with a peak of 141 hours in June 2025.
- **Higher average price despite more renewables.** In 2025, the renewable share rose slightly but the average price still increased by €10.8/MWh: prices became more extreme in both directions.

![Price drivers](images/price_drivers.png)

![Negative price hours](images/negative_price_hours.png)

## Architecture

```mermaid
flowchart LR
    A[SMARD.de<br/>CSV exports] --> B[load_raw.py<br/>clean + convert to UTC]
    B --> C[(DuckDB<br/>raw tables)]
    C --> D[dbt staging models]
    D --> E[dbt marts<br/>fct_energy_hourly<br/>agg_energy_monthly]
    E --> F[Streamlit dashboard]
    D -. 15 data tests .-> D
```

| Layer | What it does |
|---|---|
| `load_raw.py` | Reads the three SMARD exports (generation, consumption, day-ahead prices), parses the number format, converts German local time to UTC so the repeated hour on the October clock change does not create duplicates, and loads everything into DuckDB |
| `energy_dbt/models/staging` | One clean view per source; missing generation values (e.g. nuclear after the 2023 phase-out) treated as 0 |
| `energy_dbt/models/marts` | `fct_energy_hourly`: one row per hour with generation, demand and price. `agg_energy_monthly`: monthly totals, renewable share, average price, negative-price hours |
| `energy_dbt/tests` + `schema.yml` | 15 automated tests: unique and complete hours, no missing prices, renewable share always between 0% and 100% |
| `app.py` | Streamlit + Plotly dashboard with a year filter, hover tooltips, a colour-blind-safe palette and a data-table view |

## Data quality and validation

- **Validated against official figures.** The 2024 renewable generation computed here (256.2 TWh, 58.5% share) matches the Bundesnetzagentur's published 2024 figures (254.9 TWh, 59.0%) to within 1%. The remaining gap in conventional generation is likely due to pumped-storage hydro, which this pipeline counts as conventional generation.
- **A bug caught and turned into a test.** An early query returned a renewable share of 598% because one NULL value (empty nuclear column) made whole hourly sums NULL. Fixed with `COALESCE`, and a dbt test now fails if any hour's share leaves the 0–100% range.
- **Time zones handled explicitly.** All timestamps are stored in UTC and converted back to German time only for reporting.

## Run it yourself

```bash
python3 -m venv .venv && source .venv/bin/activate
python -m pip install -r requirements.txt

python load_raw.py              # load data/raw/*.csv into data/energy.duckdb
cd energy_dbt && dbt build && cd ..   # build models and run all tests
python -m streamlit run app.py  # open the dashboard
```

To use newer data, download the same three exports from [SMARD.de → Data download](https://www.smard.de/en/downloadcenter/download-market-data) (hourly resolution, CSV, English format) into `data/raw/` and run the three commands again.

## Project structure

```
data/raw/            SMARD CSV exports (generation, consumption, day-ahead prices)
load_raw.py          ingestion into DuckDB
first_queries.py     first exploratory SQL queries
energy_dbt/          dbt project: staging + mart models, tests
app.py               Streamlit dashboard
images/              dashboard screenshots
```

## Tech stack

Python · pandas · SQL · DuckDB · dbt · Streamlit · Plotly

## Next steps

- Automate a weekly data refresh with GitHub Actions
- Add a simple price forecast based on renewable share and demand

## Data source

Data: **Bundesnetzagentur | SMARD.de**, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Source data is used as published; all calculations are my own.
