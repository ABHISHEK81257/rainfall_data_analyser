# 🌧️ Rainfall Data Analyser

A Streamlit app for agriculture students to explore district-wise monthly rainfall in Telangana.

## Features
- Load a rainfall CSV (district × year × month)
- Yearly totals per district or state average
- Wettest and driest districts (average annual rainfall)
- Monsoon share (June–September as % of annual total) + monthly pattern
- Trend chart with linear trend line (mm/year, R²)
- **Level-up:** interactive district map (long-term average or any single year)
- Filters (year range, districts) and CSV download

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
```
Then open the URL shown (usually http://localhost:8501).

## CSV format
```
district,year,month,rainfall_mm
Adilabad,2020,Jun,182.4
Adilabad,2020,Jul,301.0
```
- `month`: `1–12`, `Jan`, or `January`
- Column names are case-insensitive; `rainfall` is accepted for `rainfall_mm`
- District names should match the 33 district names in `rainfall/districts.py` to appear on the map

## Data note
`data/telangana_rainfall_sample.csv` is **synthetic** (made by `data/generate_sample_data.py`)
so the app works out of the box. For real analysis, upload district rainfall data from IMD
or the Telangana State Development Planning Society (TGDPS).

## Project layout
```
app.py                     Streamlit interface
rainfall/analysis.py       loading + analysis functions (no GUI code)
rainfall/districts.py      district coordinates for the map
data/                      sample data + generator
tests/test_analysis.py     run with: pytest
```
