"""Rainfall Data Analyser - Streamlit app.  Run: streamlit run app.py"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from rainfall import analysis as ra

SAMPLE = Path(__file__).parent / "data" / "telangana_rainfall_sample.csv"

st.set_page_config(page_title="Rainfall Data Analyser", page_icon="🌧️", layout="wide")
st.title("🌧️ Rainfall Data Analyser")
st.caption("Explore district-wise monthly rainfall: yearly totals, wettest/driest districts, "
           "monsoon share and long-term trends.")

# ---------- Sidebar: data ----------
with st.sidebar:
    st.header("Data")
    upload = st.file_uploader("Upload rainfall CSV", type="csv",
                              help="Columns: district, year, month, rainfall_mm")
    st.caption("Month can be 1-12, Jan, or January. Rainfall in millimetres.")


@st.cache_data(show_spinner=False)
def _load(file_bytes: bytes | None):
    import io
    src = io.BytesIO(file_bytes) if file_bytes else SAMPLE
    return ra.load_rainfall(src)


try:
    df = _load(upload.getvalue() if upload else None)
except Exception as e:  # noqa: BLE001
    st.error(f"Could not read the CSV: {e}")
    st.stop()

if df.empty:
    st.warning("No valid rows found in the file.")
    st.stop()

if upload is None:
    st.info("Showing **synthetic sample data** (not real observations). "
            "Upload an IMD / state rainfall CSV in the sidebar to analyse real data.")

with st.sidebar:
    st.header("Filters")
    y_min, y_max = int(df["year"].min()), int(df["year"].max())
    if y_min < y_max:
        yr = st.slider("Year range", y_min, y_max, (y_min, y_max))
    else:
        yr = (y_min, y_max)
    all_d = sorted(df["district"].unique())
    chosen = st.multiselect("Districts", all_d, default=all_d)

df = df[df["year"].between(*yr) & df["district"].isin(chosen)]
if df.empty:
    st.warning("Nothing matches the current filters.")
    st.stop()

# ---------- KPIs ----------
rank = ra.district_ranking(df)
ms = ra.monsoon_share(df)
state_yr = ra.state_yearly_average(df)
trend = ra.linear_trend(state_yr["year"], state_yr["total_mm"])

c1, c2, c3, c4 = st.columns(4)
c1.metric("Avg annual rainfall", f"{rank['avg_annual_mm'].mean():,.0f} mm")
c2.metric("Wettest district", rank.iloc[0]["district"], f"{rank.iloc[0]['avg_annual_mm']:,.0f} mm")
c3.metric("Driest district", rank.iloc[-1]["district"], f"{rank.iloc[-1]['avg_annual_mm']:,.0f} mm")
c4.metric("Monsoon share (Jun-Sep)",
          f"{ms['monsoon_mm'].sum() / ms['total_mm'].sum() * 100:.0f}%")

tab_year, tab_rank, tab_monsoon, tab_trend, tab_map, tab_data = st.tabs(
    ["📅 Yearly totals", "🏆 Wettest & driest", "☔ Monsoon share",
     "📈 Trend", "🗺️ Map", "📄 Data"])

# ---------- Yearly totals ----------
with tab_year:
    totals = ra.yearly_totals(df)
    pick = st.selectbox("District", ["All districts (average)"] + sorted(totals["district"].unique()))
    if pick.startswith("All"):
        plot = state_yr
        title = "Average yearly rainfall across selected districts"
    else:
        plot = totals[totals["district"] == pick]
        title = f"Yearly rainfall - {pick}"
    fig = px.bar(plot, x="year", y="total_mm", title=title,
                 labels={"total_mm": "Rainfall (mm)", "year": "Year"})
    st.plotly_chart(fig, use_container_width=True)
    pivot = totals.pivot(index="district", columns="year", values="total_mm").round(0)
    with st.expander("Yearly totals table (mm)"):
        st.dataframe(pivot, use_container_width=True)

# ---------- Wettest / driest ----------
with tab_rank:
    n = st.slider("How many districts?", 1, max(1, min(10, len(rank))), min(5, len(rank)))
    wet, dry = ra.wettest_driest(df, n)
    a, b = st.columns(2)
    with a:
        st.subheader("Wettest")
        st.plotly_chart(px.bar(wet.iloc[::-1], x="avg_annual_mm", y="district", orientation="h",
                               labels={"avg_annual_mm": "Avg annual (mm)", "district": ""},
                               color_discrete_sequence=["#1f77b4"]), use_container_width=True)
    with b:
        st.subheader("Driest")
        st.plotly_chart(px.bar(dry.iloc[::-1], x="avg_annual_mm", y="district", orientation="h",
                               labels={"avg_annual_mm": "Avg annual (mm)", "district": ""},
                               color_discrete_sequence=["#d98c3f"]), use_container_width=True)
    st.dataframe(rank.round(1), use_container_width=True, hide_index=True)

# ---------- Monsoon share ----------
with tab_monsoon:
    st.markdown("Monsoon share = rainfall in **June-September** as a percentage of the annual total.")
    st.plotly_chart(px.bar(ms, x="district", y="monsoon_share_pct",
                           labels={"monsoon_share_pct": "Monsoon share (%)", "district": ""}),
                    use_container_width=True)
    who = st.selectbox("Monthly pattern for", ["All districts"] + sorted(df["district"].unique()))
    clim = ra.monthly_climatology(df, who)
    clim["season"] = clim["month"].astype(str).map(
        lambda m: "Monsoon" if m in ra.MONSOON_MONTHS else "Other")
    st.plotly_chart(px.bar(clim, x="month", y="avg_mm", color="season",
                           color_discrete_map={"Monsoon": "#1f77b4", "Other": "#bbbbbb"},
                           labels={"avg_mm": "Average rainfall (mm)", "month": ""},
                           title=f"Average monthly rainfall - {who}"),
                    use_container_width=True)

# ---------- Trend ----------
with tab_trend:
    scope = st.selectbox("Trend for", ["All districts (average)"] + sorted(df["district"].unique()),
                         key="trend_scope")
    series = state_yr if scope.startswith("All") else \
        ra.yearly_totals(df).query("district == @scope")[["year", "total_mm"]]
    t = ra.linear_trend(series["year"], series["total_mm"])
    fig = px.line(series, x="year", y="total_mm", markers=True,
                  labels={"total_mm": "Rainfall (mm)", "year": "Year"},
                  title=f"Yearly rainfall trend - {scope}")
    if pd.notna(t["slope"]):
        xs = series["year"]
        fig.add_scatter(x=xs, y=t["slope"] * xs + t["intercept"], mode="lines",
                        name="Linear trend", line=dict(dash="dash", color="crimson"))
        direction = "increasing" if t["slope"] > 0 else "decreasing"
        st.metric("Trend", f"{t['slope']:+.1f} mm / year", f"R² = {t['r2']:.2f}")
        st.caption(f"Rainfall is {direction} on average. A low R² means year-to-year "
                   "variation is large relative to the trend - treat it with caution.")
    else:
        st.info("Need at least two years of data to fit a trend.")
    st.plotly_chart(fig, use_container_width=True)

# ---------- Map ----------
with tab_map:
    mode = st.radio("Show", ["Long-term average", "Single year"], horizontal=True)
    year = None
    if mode == "Single year":
        year = st.select_slider("Year", options=sorted(df["year"].unique()))
    mt = ra.map_table(df, year)
    if mt.empty:
        st.info("No map coordinates available for the districts in this data.")
    else:
        fig = px.scatter_map(mt, lat="lat", lon="lon", size="total_mm", color="total_mm",
                             hover_name="district", hover_data={"lat": False, "lon": False,
                                                                "total_mm": ":.0f"},
                             color_continuous_scale="Blues", size_max=28, zoom=6.2,
                             center={"lat": 17.9, "lon": 79.0},
                             labels={"total_mm": "Rainfall (mm)"}, height=620)
        fig.update_layout(map_style="open-street-map", margin=dict(l=0, r=0, t=0, b=0))
        st.plotly_chart(fig, use_container_width=True)
        st.caption("Bubble position = approximate district centre.")

# ---------- Data ----------
with tab_data:
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button("Download filtered data (CSV)", df.to_csv(index=False).encode(),
                       "rainfall_filtered.csv", "text/csv")
