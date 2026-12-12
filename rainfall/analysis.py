"""Core analysis functions (no GUI code, so they are easy to test)."""
from __future__ import annotations

import io
from typing import IO, Union

import numpy as np
import pandas as pd

from .districts import DISTRICT_COORDS

MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun",
          "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
MONSOON_MONTHS = ["Jun", "Jul", "Aug", "Sep"]  # south-west monsoon

REQUIRED = ["district", "year", "month", "rainfall_mm"]

_MONTH_LOOKUP = {m.lower(): m for m in MONTHS}
_MONTH_LOOKUP.update({
    "january": "Jan", "february": "Feb", "march": "Mar", "april": "Apr",
    "june": "Jun", "july": "Jul", "august": "Aug", "september": "Sep",
    "sept": "Sep", "october": "Oct", "november": "Nov", "december": "Dec",
})


def _normalise_month(value) -> str | None:
    """Accept 1-12, 'Jan', 'january', ... and return the 3-letter name."""
    s = str(value).strip().lower()
    if s.isdigit() and 1 <= int(s) <= 12:
        return MONTHS[int(s) - 1]
    return _MONTH_LOOKUP.get(s)


def load_rainfall(source: Union[str, IO]) -> pd.DataFrame:
    """Load a long-format CSV: district, year, month, rainfall_mm.

    Column names are matched case-insensitively. Rows with unreadable
    month/year/rainfall values are dropped; negative rainfall is invalid.
    """
    df = pd.read_csv(source)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    if "rainfall" in df.columns and "rainfall_mm" not in df.columns:
        df = df.rename(columns={"rainfall": "rainfall_mm"})

    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(
            f"CSV is missing column(s): {', '.join(missing)}. "
            f"Expected: {', '.join(REQUIRED)}"
        )

    df = df[REQUIRED].copy()
    df["district"] = df["district"].astype(str).str.strip().str.title()
    df["month"] = df["month"].map(_normalise_month)
    df["year"] = pd.to_numeric(df["year"], errors="coerce")
    df["rainfall_mm"] = pd.to_numeric(df["rainfall_mm"], errors="coerce")
    df = df.dropna(subset=REQUIRED)
    df = df[df["rainfall_mm"] >= 0]
    df["year"] = df["year"].astype(int)
    df["month"] = pd.Categorical(df["month"], categories=MONTHS, ordered=True)
    return df.reset_index(drop=True)


def yearly_totals(df: pd.DataFrame) -> pd.DataFrame:
    """Total rainfall per district per year (mm)."""
    return (df.groupby(["district", "year"], as_index=False)["rainfall_mm"]
              .sum().rename(columns={"rainfall_mm": "total_mm"}))


def state_yearly_average(df: pd.DataFrame) -> pd.DataFrame:
    """Average of district yearly totals, per year."""
    t = yearly_totals(df)
    return t.groupby("year", as_index=False)["total_mm"].mean()


def district_ranking(df: pd.DataFrame) -> pd.DataFrame:
    """Average annual rainfall per district, sorted wettest first."""
    t = yearly_totals(df)
    r = (t.groupby("district", as_index=False)["total_mm"].mean()
           .rename(columns={"total_mm": "avg_annual_mm"})
           .sort_values("avg_annual_mm", ascending=False)
           .reset_index(drop=True))
    r.insert(0, "rank", r.index + 1)
    return r


def wettest_driest(df: pd.DataFrame, n: int = 5):
    r = district_ranking(df)
    return r.head(n), r.tail(n).sort_values("avg_annual_mm").reset_index(drop=True)


def monsoon_share(df: pd.DataFrame) -> pd.DataFrame:
    """Percent of each district's rainfall that falls in Jun-Sep."""
    total = df.groupby("district")["rainfall_mm"].sum()
    monsoon = (df[df["month"].isin(MONSOON_MONTHS)]
               .groupby("district")["rainfall_mm"].sum()
               .reindex(total.index, fill_value=0.0))
    out = pd.DataFrame({
        "total_mm": total,
        "monsoon_mm": monsoon,
        "monsoon_share_pct": np.where(total > 0, monsoon / total * 100, np.nan),
    }).reset_index()
    return out.sort_values("monsoon_share_pct", ascending=False).reset_index(drop=True)


def monthly_climatology(df: pd.DataFrame, district: str | None = None) -> pd.DataFrame:
    """Average rainfall for each calendar month (optionally one district)."""
    d = df if district in (None, "All districts") else df[df["district"] == district]
    per = d.groupby(["district", "year", "month"], observed=True)["rainfall_mm"].sum()
    out = per.groupby("month", observed=True).mean().reindex(MONTHS).reset_index()
    return out.rename(columns={"rainfall_mm": "avg_mm"})


def linear_trend(years, values) -> dict:
    """Least-squares trend. Returns slope (mm/yr), intercept, r2."""
    x = np.asarray(years, dtype=float)
    y = np.asarray(values, dtype=float)
    if len(x) < 2 or np.ptp(x) == 0:
        return {"slope": float("nan"), "intercept": float("nan"), "r2": float("nan")}
    slope, intercept = np.polyfit(x, y, 1)
    pred = slope * x + intercept
    ss_res = float(np.sum((y - pred) ** 2))
    ss_tot = float(np.sum((y - y.mean()) ** 2))
    r2 = 1 - ss_res / ss_tot if ss_tot > 0 else float("nan")
    return {"slope": float(slope), "intercept": float(intercept), "r2": float(r2)}


def map_table(df: pd.DataFrame, year: int | None = None) -> pd.DataFrame:
    """District values with coordinates. year=None -> long-term average."""
    t = yearly_totals(df)
    if year is None:
        v = t.groupby("district", as_index=False)["total_mm"].mean()
    else:
        v = t[t["year"] == year][["district", "total_mm"]]
    v["lat"] = v["district"].map(lambda d: DISTRICT_COORDS.get(d, (np.nan, np.nan))[0])
    v["lon"] = v["district"].map(lambda d: DISTRICT_COORDS.get(d, (np.nan, np.nan))[1])
    return v.dropna(subset=["lat", "lon"]).reset_index(drop=True)
