"""Load the SMARD CSV exports in data/raw into a DuckDB database.

Each CSV becomes one table, e.g.
  Actual_generation_2024..._Hour.csv  ->  raw_actual_generation
Column names are cleaned:  'Wind onshore [MWh] Calculated resolutions'  ->  wind_onshore_mwh
Timestamps are converted from German local time to UTC, so the repeated
2 AM hour on the October clock change does not create duplicates.
"""
import re
from pathlib import Path

import duckdb
import pandas as pd

RAW_DIR = Path("data/raw")
DB_PATH = Path("data/energy.duckdb")


def table_name(file: Path) -> str:
    """'Actual_generation_202401010000_..._Hour.csv' -> 'raw_actual_generation'."""
    base = re.split(r"_\d{8,}", file.stem)[0]
    return "raw_" + re.sub(r"[^a-z0-9]+", "_", base.lower()).strip("_")


def clean_column(name: str) -> str:
    """'Wind onshore [MWh] Calculated resolutions' -> 'wind_onshore_mwh'."""
    unit = ""
    match = re.search(r"\[(.*?)\]", name)
    if match:
        unit = "_" + match.group(1).replace("€", "eur").replace("/", "_")
    name = re.sub(r"\[.*?\]", "", name)
    name = re.sub(r"(Calculated|Original) resolutions", "", name)
    name = re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")
    return (name + unit.lower()).replace("__", "_")


def load_csv(file: Path) -> pd.DataFrame:
    # English export: ',' = thousands separator, '.' = decimal point, '-' = missing
    df = pd.read_csv(file, sep=";", thousands=",", decimal=".", na_values="-")
    start_local = pd.to_datetime(df["Start date"], format="%b %d, %Y %I:%M %p")
    # Local German time -> UTC. 'infer' resolves the repeated October hour by row order.
    df.insert(0, "start_utc", start_local.dt.tz_localize("Europe/Berlin", ambiguous="infer")
              .dt.tz_convert("UTC").dt.tz_localize(None))
    df = df.drop(columns=["Start date", "End date"])
    df.columns = ["start_utc"] + [clean_column(c) for c in df.columns[1:]]
    return df


def main() -> None:
    con = duckdb.connect(str(DB_PATH))
    for file in sorted(RAW_DIR.glob("*.csv")):
        df = load_csv(file)
        name = table_name(file)
        con.execute(f"CREATE OR REPLACE TABLE {name} AS SELECT * FROM df")
        duplicates = len(df) - df["start_utc"].nunique()
        print(f"{name}: {len(df):,} rows, {df.shape[1]} columns, "
              f"{df['start_utc'].min()} -> {df['start_utc'].max()} UTC, "
              f"duplicate hours: {duplicates}")
        print("   columns:", ", ".join(df.columns))
    con.close()
    print(f"\nSaved to {DB_PATH}")


if __name__ == "__main__":
    main()
