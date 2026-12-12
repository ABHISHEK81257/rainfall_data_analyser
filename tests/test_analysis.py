import io
import pandas as pd
from rainfall import analysis as ra

CSV = """District,Year,Month,Rainfall
adilabad,2020,6,100
adilabad,2020,Jan,50
adilabad,2021,July,300
hyderabad,2020,Jun,40
hyderabad,2020,Dec,60
hyderabad,2021,bad,10
hyderabad,2021,Aug,-5
"""

def load():
    return ra.load_rainfall(io.StringIO(CSV))

def test_load_cleans_rows():
    df = load()
    assert len(df) == 5                      # bad month + negative dropped
    assert set(df.district) == {"Adilabad", "Hyderabad"}

def test_yearly_and_ranking():
    df = load()
    t = ra.yearly_totals(df)
    assert t.query("district=='Adilabad' and year==2020").total_mm.iloc[0] == 150
    r = ra.district_ranking(df)
    assert r.iloc[0].district == "Adilabad"   # (150+300)/2=225 vs 100

def test_monsoon_share():
    ms = ra.monsoon_share(load()).set_index("district")
    assert round(ms.loc["Adilabad", "monsoon_share_pct"], 1) == round(400 / 450 * 100, 1)
    assert ms.loc["Hyderabad", "monsoon_share_pct"] == 40

def test_trend():
    t = ra.linear_trend([2000, 2001, 2002], [10, 20, 30])
    assert abs(t["slope"] - 10) < 1e-9 and abs(t["r2"] - 1) < 1e-9

def test_map_table():
    assert len(ra.map_table(load())) == 2
