"""Generate a SYNTHETIC sample dataset (not real observations).

Replace data/telangana_rainfall_sample.csv with real IMD / Telangana State
Development Planning Society (TGDPS) district rainfall data for actual study.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rainfall.districts import DISTRICT_COORDS  # noqa: E402
from rainfall.analysis import MONTHS  # noqa: E402

rng = np.random.default_rng(42)
# typical share of annual rain by month (Jan..Dec), monsoon-heavy
SHARE = np.array([0.5, 0.8, 1.2, 2.0, 3.5, 14, 22, 22, 16, 11, 5, 2], float)
SHARE /= SHARE.sum()

rows = []
for district, (lat, lon) in DISTRICT_COORDS.items():
    base = 800 + (lat - 16) * 35 + (lon - 77) * 12 + rng.normal(0, 40)
    for year in range(2005, 2024):
        annual = max(250, base * rng.lognormal(0, 0.18) + (year - 2005) * 2.5)
        for m, s in zip(MONTHS, SHARE):
            mm = annual * s * rng.lognormal(0, 0.35)
            rows.append((district, year, m, round(float(mm), 1)))

out = Path(__file__).with_name("telangana_rainfall_sample.csv")
pd.DataFrame(rows, columns=["district", "year", "month", "rainfall_mm"]).to_csv(out, index=False)
print(f"Wrote {out} ({len(rows)} rows)")
