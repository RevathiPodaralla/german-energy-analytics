"""German Electricity Market Dashboard (Streamlit).

Run from the project folder:   streamlit run app.py
Reads the dbt tables fct_energy_hourly and agg_energy_monthly from data/energy.duckdb.
"""
import duckdb
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DB_PATH = "data/energy.duckdb"

# Colour-blind-safe categorical palette, always used in this order
BLUE, ORANGE, AQUA, YELLOW = "#257de0", "#f47230", "#00b894", "#f2a600"
TEXT, MUTED, GRID = "#191919", "#666666", "#ececec"

st.set_page_config(page_title="German Electricity Market", layout="wide")


# ── Data ─────────────────────────────────────────────────────────
@st.cache_data
def load(sql: str) -> pd.DataFrame:
    with duckdb.connect(DB_PATH, read_only=True) as con:
        return con.execute(sql).df()


monthly = load("SELECT * FROM agg_energy_monthly ORDER BY month")
monthly["month"] = pd.to_datetime(monthly["month"])
monthly["year"] = monthly["month"].dt.year
monthly["other_renewable_twh"] = monthly["renewable_twh"] - monthly["solar_twh"] - monthly["wind_twh"]

hourly = load("""
    SELECT start_local, renewable_share, price_eur_mwh,
           year(start_local) AS year, month(start_local) AS month, hour(start_local) AS hour
    FROM fct_energy_hourly
""")

# ── Header and filter ───────────────────────────────────────────
st.title("German Electricity Market")
st.caption("Hourly generation, demand and day-ahead prices for Germany · "
           "Source: Bundesnetzagentur | SMARD.de (CC BY 4.0)")

years = sorted(monthly["year"].unique())
choice = st.radio("Period", ["All years"] + [str(y) for y in years], horizontal=True)
selected = years if choice == "All years" else [int(choice)]
m = monthly[monthly["year"].isin(selected)]
h = hourly[hourly["year"].isin(selected)]


def style(fig: go.Figure, y_title: str, height: int = 340) -> go.Figure:
    """Shared look: one y-axis, quiet grid, legend above the plot."""
    fig.update_layout(
        height=height, margin=dict(l=10, r=10, t=10, b=10),
        plot_bgcolor="white", paper_bgcolor="white",
        font=dict(color=TEXT, size=13), hoverlabel=dict(bgcolor="white", font_color=TEXT),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title=None,
                    font=dict(color=TEXT)),
        bargap=0.25, barcornerradius=4,
    )
    fig.update_xaxes(showgrid=False, linecolor=GRID, tickfont=dict(color=MUTED))
    fig.update_yaxes(title=y_title, gridcolor=GRID, zeroline=False,
                     tickfont=dict(color=MUTED), title_font=dict(color=MUTED))
    return fig


# ── KPI tiles ───────────────────────────────────────────────────
def year_kpis(year: int) -> dict:
    y = monthly[monthly["year"] == year]
    hy = hourly[hourly["year"] == year]
    return {
        "share": 100 * y["renewable_twh"].sum() / (y["renewable_twh"].sum() + y["conventional_twh"].sum()),
        "price": hy["price_eur_mwh"].mean(),
        "negative": int(y["negative_price_hours"].sum()),
    }


latest = max(selected)
k = year_kpis(latest)
prev = year_kpis(latest - 1) if latest - 1 in years else None
c1, c2, c3 = st.columns(3)
c1.metric(f"Renewable share of generation {latest}", f"{k['share']:.1f}%",
          f"{k['share'] - prev['share']:+.1f} pp vs {latest - 1}" if prev else None)
c2.metric(f"Average day-ahead price {latest}", f"{k['price']:.1f} €/MWh",
          f"{k['price'] - prev['price']:+.1f} €/MWh vs {latest - 1}" if prev else None,
          delta_color="inverse")
c3.metric(f"Hours with negative prices {latest}", f"{k['negative']:,}",
          f"{k['negative'] - prev['negative']:+,} vs {latest - 1}" if prev else None,
          delta_color="off")

# ── Row 1: generation mix + renewable share ─────────────────────
left, right = st.columns(2)
with left:
    st.subheader("Monthly generation mix")
    fig = go.Figure()
    for col, name, color in [("wind_twh", "Wind", BLUE), ("solar_twh", "Solar", ORANGE),
                             ("other_renewable_twh", "Other renewables", AQUA),
                             ("conventional_twh", "Conventional", YELLOW)]:
        fig.add_bar(x=m["month"], y=m[col], name=name, marker_color=color,
                    marker_line=dict(color="white", width=2),
                    hovertemplate=f"{name}: %{{y:.1f}} TWh<extra>%{{x|%b %Y}}</extra>")
    fig.update_layout(barmode="stack", barcornerradius=0, legend_traceorder="normal")
    st.plotly_chart(style(fig, "TWh"), width="stretch")

with right:
    st.subheader("Renewable share of generation")
    fig = go.Figure(go.Scatter(
        x=m["month"], y=m["renewable_share_pct"], mode="lines+markers",
        line=dict(color=BLUE, width=2), marker=dict(size=8, line=dict(color="white", width=2)),
        hovertemplate="%{y:.1f}%<extra>%{x|%b %Y}</extra>"))
    fig = style(fig, "% of generation")
    fig.update_yaxes(range=[0, 100], ticksuffix="%")
    st.plotly_chart(fig, width="stretch")

# ── Row 2: price drivers ────────────────────────────────────────
left, right = st.columns(2)
with left:
    st.subheader("More renewables, lower prices")
    st.caption("Average day-ahead price by the hour's renewable share")
    bands = pd.cut(h["renewable_share"] * 100, bins=range(0, 101, 10), include_lowest=True)
    by_band = h.groupby(bands, observed=True)["price_eur_mwh"].agg(["mean", "size"]).reset_index()
    labels = [f"{int(b.left) if b.left > 0 else 0}–{int(b.right)}%" for b in by_band["renewable_share"]]
    fig = go.Figure(go.Bar(
        x=labels, y=by_band["mean"], marker_color=BLUE, customdata=by_band["size"],
        hovertemplate="Renewable share %{x}<br>Avg price: %{y:.1f} €/MWh<br>"
                      "Hours: %{customdata:,}<extra></extra>"))
    fig = style(fig, "€/MWh")
    fig.update_xaxes(title="Renewable share of generation in that hour",
                     title_font=dict(color=MUTED))
    st.plotly_chart(fig, width="stretch")

with right:
    st.subheader("The solar price dip")
    st.caption("Average price by hour of day (German time), summer vs winter")
    seasons = {"Summer (Jun–Aug)": ([6, 7, 8], BLUE), "Winter (Dec–Feb)": ([12, 1, 2], ORANGE)}
    fig = go.Figure()
    for name, (months, color) in seasons.items():
        prof = h[h["month"].isin(months)].groupby("hour")["price_eur_mwh"].mean()
        fig.add_scatter(x=prof.index, y=prof.values, mode="lines", name=name,
                        line=dict(color=color, width=2),
                        hovertemplate=f"{name}<br>%{{x}}:00 – %{{y:.1f}} €/MWh<extra></extra>")
    fig = style(fig, "€/MWh")
    fig.update_xaxes(title="Hour of day", dtick=3, title_font=dict(color=MUTED))
    st.plotly_chart(fig, width="stretch")

# ── Row 3: negative prices ──────────────────────────────────────
st.subheader("Hours with negative electricity prices per month")
fig = go.Figure(go.Bar(x=m["month"], y=m["negative_price_hours"], marker_color=BLUE,
                       hovertemplate="%{y} hours<extra>%{x|%b %Y}</extra>"))
st.plotly_chart(style(fig, "Hours", height=300), width="stretch")

# ── Table view (accessibility + exact numbers) ──────────────────
with st.expander("Show monthly data table"):
    table = m.drop(columns=["year"]).copy()
    table["month"] = table["month"].dt.strftime("%Y-%m")
    st.dataframe(table, hide_index=True, width="stretch")
