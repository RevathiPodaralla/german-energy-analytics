"""First SQL questions on the German electricity data."""
import duckdb

con = duckdb.connect("data/energy.duckdb", read_only=True)


def show(title: str, sql: str) -> None:
    print(f"\n=== {title} ===")
    print(con.sql(sql))


show("Tables in the database", "SHOW TABLES")

# Hours are stored in UTC; convert back to German time when grouping by year or month.
show("Renewable share of generation per year", """
    WITH gen AS (
        -- COALESCE(x, 0) turns a missing value (NULL) into 0.
        -- Without it, one NULL makes the whole sum for that hour NULL.
        SELECT
            year(timezone('Europe/Berlin', timezone('UTC', start_utc))) AS year,
            COALESCE(biomass_mwh, 0) + COALESCE(hydropower_mwh, 0)
              + COALESCE(wind_offshore_mwh, 0) + COALESCE(wind_onshore_mwh, 0)
              + COALESCE(photovoltaics_mwh, 0) + COALESCE(other_renewable_mwh, 0)   AS renewable_mwh,
            COALESCE(nuclear_mwh, 0) + COALESCE(lignite_mwh, 0)
              + COALESCE(hard_coal_mwh, 0) + COALESCE(fossil_gas_mwh, 0)
              + COALESCE(hydro_pumped_storage_mwh, 0)
              + COALESCE(other_conventional_mwh, 0)                                AS conventional_mwh
        FROM raw_actual_generation
    )
    SELECT
        year,
        round(sum(renewable_mwh) / 1e6, 1)                                      AS renewable_twh,
        round(sum(conventional_mwh) / 1e6, 1)                                   AS conventional_twh,
        round(100 * sum(renewable_mwh) / sum(renewable_mwh + conventional_mwh), 1) AS renewable_share_pct
    FROM gen
    GROUP BY year
    ORDER BY year
""")

show("Top 5 months for solar generation", """
    SELECT
        strftime(timezone('Europe/Berlin', timezone('UTC', start_utc)), '%Y-%m') AS month,
        round(sum(photovoltaics_mwh) / 1e6, 2)                               AS solar_twh
    FROM raw_actual_generation
    GROUP BY month
    ORDER BY solar_twh DESC
    LIMIT 5
""")

# Count missing values (NULL) in every column of every table
for table in ["raw_actual_generation", "raw_actual_consumption", "raw_day_ahead_prices"]:
    columns = [row[0] for row in con.execute(f"DESCRIBE {table}").fetchall()]
    counts = ",\n        ".join(f"count(*) - count({c}) AS {c}" for c in columns)
    print(f"\n=== Missing values in {table} (rows: {con.execute(f'SELECT count(*) FROM {table}').fetchone()[0]:,}) ===")
    result = con.execute(f"SELECT\n        {counts}\n    FROM {table}").fetchone()
    for column, missing in zip(columns, result):
        if missing:
            print(f"   {column}: {missing:,} missing")
    if not any(result):
        print("   none")

con.close()
