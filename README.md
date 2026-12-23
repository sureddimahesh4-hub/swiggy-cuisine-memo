# Swiggy Cuisine and Price-Tier Category Investment Memo

End-to-end data cleaning, reconciliation, pivot analysis, statistical decision modeling, dashboard specification, and executive recommendation memo for a synthetic Tier-1 restaurant dataset (150 raw listings -> 132 cleaned listings, 68,496 total 30-day orders).

## Project Structure

- `raw_data.csv` — Unmodified 150-row raw dataset (7 columns).
- `Swiggy_Cuisine_Workbook.xlsx` — 6-tab workbook (`Raw_Data`, `Lookups`, `Cleaned_Data`, `Pivots`, `Stats`, `Dashboard`) with live Excel/Google Sheets formulas.
- `Swiggy_Cuisine_Investment_Memo_Doc.md` — Complete written deliverable containing **Parts A, B, C, D, and E** ready to copy into Google Docs.
- `analyze_project.py` — Independent data profiling, defect detection, reconciliation, pivot, stats, and slicer verification script.
- `build_workbook.py` — Reproducible generator for `Swiggy_Cuisine_Workbook.xlsx` (plus XML validation).
- `generate_doc.py` — Reproducible generator for `Swiggy_Cuisine_Investment_Memo_Doc.md` with automated word-count and formatting QA assertions.
- `requirements.txt` — Python dependencies (`pandas`, `numpy`).

## Key Findings

- **Data Cleaning:** `150` raw rows -> dropped `9` duplicates (`D1`), `6` blank order counts (`D5`), and `3` entry errors `> 3,000` (`D6`) -> **`132` retained rows** (`68,496` total 30-day orders).
- **Recommended Cuisines (Decision Rule):**
  1. **Biryani** (Median: `700`, Listings: `15`, Stdev/Mean: `0.29`, Top tier: Mid `INR 300–599`)
  2. **Pizza** (Median: `568`, Listings: `13`, Stdev/Mean: `0.25`, Top tier: Mid `INR 300–599`)
  3. **South Indian** (Median: `520`, Listings: `19`, Stdev/Mean: `0.24`, Top tier: Budget `below INR 300`)
- **Watch-list / Exclusions:**
  - **Healthy Food** — `Watch-list: volatile` (stdev/mean `0.69 > 0.60`)
  - **Desserts** — `Excluded: fewer than 10 listings` (`9 < 10`)

## Reproduce Locally

```bash
pip install -r requirements.txt
python analyze_project.py
python build_workbook.py
python generate_doc.py
```
