import csv
import math
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_CSV = BASE_DIR / "raw_data.csv"
OUT_XLSX = BASE_DIR / "Swiggy_Cuisine_Workbook.xlsx"

# Load raw CSV exactly
with open(RAW_CSV, "r", encoding="utf-8", newline="") as f:
    raw_rows = list(csv.reader(f))

assert len(raw_rows) == 151
raw_header = raw_rows[0]
raw_data = raw_rows[1:]

# Lookup tables
CUISINE_ALIASES = [
    ("biriyani", "Biryani"),
    ("biryani", "Biryani"),
    ("briyani", "Biryani"),
    ("burger", "Burgers"),
    ("burgers", "Burgers"),
    ("burgrs", "Burgers"),
    ("chineese", "Chinese"),
    ("chinese", "Chinese"),
    ("chinese food", "Chinese"),
    ("deserts", "Desserts"),
    ("dessert", "Desserts"),
    ("desserts", "Desserts"),
    ("health food", "Healthy Food"),
    ("healthy", "Healthy Food"),
    ("healthy food", "Healthy Food"),
    ("n. indian", "North Indian"),
    ("north indian", "North Indian"),
    ("north-indian", "North Indian"),
    ("nth indian", "North Indian"),
    ("piza", "Pizza"),
    ("pizza", "Pizza"),
    ("pizzas", "Pizza"),
    ("s. indian", "South Indian"),
    ("south indian", "South Indian"),
    ("south-indian", "South Indian"),
]
CUISINE_MAP = dict(CUISINE_ALIASES)

CITY_MAP_LIST = [
    ("BLR", "Bengaluru"),
    ("CHE", "Chennai"),
    ("DEL", "Delhi"),
    ("HYD", "Hyderabad"),
    ("MUM", "Mumbai"),
    ("PUN", "Pune"),
]
CITY_MAP = dict(CITY_MAP_LIST)

TIER_RULES = [
    ("Budget", 0, 299),
    ("Mid", 300, 599),
    ("Premium", 600, "No upper limit"),
]

CUISINES = sorted(set(CUISINE_MAP.values()))
CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"]
TIERS = ["Budget", "Mid", "Premium"]


def col_letter(idx: int) -> str:
    res = ""
    while idx > 0:
        idx, rem = divmod(idx - 1, 26)
        res = chr(65 + rem) + res
    return res


def cell_xml(ref: str, val=None, formula: str = None, style: int = 0) -> str:
    s_attr = f' s="{style}"' if style else ""
    if formula is not None:
        f_xml = f"<f>{escape(formula)}</f>"
        if val is None or val == "":
            return f'<c r="{ref}"{s_attr}>{f_xml}</c>'
        elif isinstance(val, bool):
            return f'<c r="{ref}"{s_attr} t="b">{f_xml}<v>{1 if val else 0}</v></c>'
        elif isinstance(val, (int, float)):
            return f'<c r="{ref}"{s_attr}>{f_xml}<v>{val}</v></c>'
        else:
            return f'<c r="{ref}"{s_attr} t="str">{f_xml}<v>{escape(str(val))}</v></c>'
    else:
        if val is None or val == "":
            return ""
        elif isinstance(val, bool):
            return f'<c r="{ref}"{s_attr} t="b"><v>{1 if val else 0}</v></c>'
        elif isinstance(val, (int, float)):
            return f'<c r="{ref}"{s_attr}><v>{val}</v></c>'
        else:
            return f'<c r="{ref}"{s_attr} t="inlineStr"><is><t>{escape(str(val))}</t></is></c>'


def build_sheet_xml(grid: dict, col_widths: dict = None) -> str:
    # grid maps (row_1idx, col_1idx) -> (val, formula, style)
    rows_map = {}
    for (r, c), item in grid.items():
        rows_map.setdefault(r, {})[c] = item

    cols_xml = ""
    if col_widths:
        col_defs = []
        for c_idx, width in sorted(col_widths.items()):
            col_defs.append(f'<col min="{c_idx}" max="{c_idx}" width="{width}" customWidth="1"/>')
        cols_xml = "<cols>" + "".join(col_defs) + "</cols>"

    row_xmls = []
    for r in sorted(rows_map.keys()):
        cells = []
        for c in sorted(rows_map[r].keys()):
            val, formula, style = rows_map[r][c]
            c_str = cell_xml(f"{col_letter(c)}{r}", val=val, formula=formula, style=style)
            if c_str:
                cells.append(c_str)
        if cells:
            row_xmls.append(f'<row r="{r}">{"".join(cells)}</row>')

    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
        f"{cols_xml}"
        f'<sheetData>{"".join(row_xmls)}</sheetData>'
        "</worksheet>"
    )


# Styles:
# 0: default
# 1: bold header
# 2: integer (#,##0)
# 3: 1 decimal (0.0)
# 4: 2 decimals (0.00)
# 5: percent 1 decimal (0.0%)
# 6: bold integer (#,##0)
# 7: bold 1 decimal (0.0)
# 8: bold percent 1 decimal (0.0%)
STYLES_XML = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">
  <numFmts count="4">
    <numFmt numFmtId="164" formatCode="#,##0"/>
    <numFmt numFmtId="165" formatCode="0.0"/>
    <numFmt numFmtId="166" formatCode="0.00"/>
    <numFmt numFmtId="167" formatCode="0.0%"/>
  </numFmts>
  <fonts count="2">
    <font><sz val="11"/><name val="Calibri"/></font>
    <font><b/><sz val="11"/><name val="Calibri"/></font>
  </fonts>
  <fills count="3">
    <fill><patternFill patternType="none"/></fill>
    <fill><patternFill patternType="gray125"/></fill>
    <fill><patternFill patternType="solid"><fgColor rgb="FFEFEFEF"/></patternFill></fill>
  </fills>
  <borders count="1">
    <border><left/><right/><top/><bottom/><diagonal/></border>
  </borders>
  <cellStyleXfs count="1">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0"/>
  </cellStyleXfs>
  <cellXfs count="9">
    <xf numFmtId="0" fontId="0" fillId="0" borderId="0" xfId="0"/>
    <xf numFmtId="0" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1"/>
    <xf numFmtId="164" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
    <xf numFmtId="165" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
    <xf numFmtId="166" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
    <xf numFmtId="167" fontId="0" fillId="0" borderId="0" xfId="0" applyNumberFormat="1"/>
    <xf numFmtId="164" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyNumberFormat="1"/>
    <xf numFmtId="165" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyNumberFormat="1"/>
    <xf numFmtId="167" fontId="1" fillId="2" borderId="0" xfId="0" applyFont="1" applyFill="1" applyNumberFormat="1"/>
  </cellXfs>
</styleSheet>"""


# 1. Raw_Data
raw_grid = {}
for c_idx, h in enumerate(raw_header, start=1):
    raw_grid[(1, c_idx)] = (h, None, 1)
for r_idx, row in enumerate(raw_data, start=2):
    for c_idx, val in enumerate(row, start=1):
        if c_idx in (6, 7):
            if val == "":
                continue
            try:
                v = int(val)
            except ValueError:
                v = val
            raw_grid[(r_idx, c_idx)] = (v, None, 0)
        else:
            if val == "":
                continue
            raw_grid[(r_idx, c_idx)] = (val, None, 0)

# 2. Lookups
lookups_grid = {}
lookups_grid[(1, 1)] = ("raw_label", None, 1)
lookups_grid[(1, 2)] = ("cuisine_clean", None, 1)
for i, (rl, cc) in enumerate(CUISINE_ALIASES, start=2):
    lookups_grid[(i, 1)] = (rl, None, 0)
    lookups_grid[(i, 2)] = (cc, None, 0)

lookups_grid[(1, 4)] = ("city_code", None, 1)
lookups_grid[(1, 5)] = ("city_clean", None, 1)
for i, (code, name) in enumerate(CITY_MAP_LIST, start=2):
    lookups_grid[(i, 4)] = (code, None, 0)
    lookups_grid[(i, 5)] = (name, None, 0)

lookups_grid[(1, 7)] = ("price_tier", None, 1)
lookups_grid[(1, 8)] = ("min_inr", None, 1)
lookups_grid[(1, 9)] = ("max_inr", None, 1)
for i, (tier, lo, hi) in enumerate(TIER_RULES, start=2):
    lookups_grid[(i, 7)] = (tier, None, 0)
    lookups_grid[(i, 8)] = (lo, None, 0)
    lookups_grid[(i, 9)] = (hi, None, 0)

# 3. Cleaned_Data
cleaned_grid = {}
top_headers = raw_header + ["dup_flag", "cuisine_clean", "city_clean", "price_inr", "price_tier", "keep_flag"]
for c_idx, h in enumerate(top_headers, start=1):
    cleaned_grid[(1, c_idx)] = (h, None, 1)

seen_ids = set()
retained_rows = []
for r_idx, row in enumerate(raw_data, start=2):
    rid, rname, ccode, city, raw_cuis, raw_price, raw_orders = row
    # Copy raw values into A:G
    cleaned_grid[(r_idx, 1)] = (rid, None, 0)
    cleaned_grid[(r_idx, 2)] = (rname, None, 0)
    cleaned_grid[(r_idx, 3)] = (ccode, None, 0)
    if city != "":
        cleaned_grid[(r_idx, 4)] = (city, None, 0)
    cleaned_grid[(r_idx, 5)] = (raw_cuis, None, 0)
    try:
        p_raw_val = int(raw_price)
    except ValueError:
        p_raw_val = raw_price
    cleaned_grid[(r_idx, 6)] = (p_raw_val, None, 0)
    if raw_orders != "":
        cleaned_grid[(r_idx, 7)] = (int(raw_orders), None, 0)

    is_dup = rid in seen_ids
    seen_ids.add(rid)
    cuis_clean = CUISINE_MAP[raw_cuis.strip().lower()]
    city_clean = CITY_MAP[ccode]
    p_inr = int(raw_price.replace("INR ", "").strip())
    tier = "Budget" if p_inr < 300 else ("Mid" if p_inr < 600 else "Premium")
    is_keep = (not is_dup) and (raw_orders != "") and (int(raw_orders) <= 3000)
    keep_str = "KEEP" if is_keep else "DROP"

    cleaned_grid[(r_idx, 8)] = (is_dup, f"COUNTIF($A$2:A{r_idx},A{r_idx})>1", 0)
    cleaned_grid[(r_idx, 9)] = (cuis_clean, f"VLOOKUP(TRIM(E{r_idx}),Lookups!$A$2:$B$26,2,FALSE)", 0)
    cleaned_grid[(r_idx, 10)] = (city_clean, f"VLOOKUP(C{r_idx},Lookups!$D$2:$E$7,2,FALSE)", 0)
    cleaned_grid[(r_idx, 11)] = (p_inr, f'VALUE(SUBSTITUTE(F{r_idx},"INR ",""))', 2)
    cleaned_grid[(r_idx, 12)] = (tier, f"IF(K{r_idx}<Lookups!$H$3,Lookups!$G$2,IF(K{r_idx}<Lookups!$H$4,Lookups!$G$3,Lookups!$G$4))", 0)
    cleaned_grid[(r_idx, 13)] = (keep_str, f'IF(OR(H{r_idx}=TRUE,G{r_idx}="",G{r_idx}>3000),"DROP","KEEP")', 0)

    if is_keep:
        retained_rows.append([rid, rname, ccode, city_clean, cuis_clean, p_inr, tier, int(raw_orders)])

assert len(retained_rows) == 132

# Clean block in A159:H291 (header in 159, data in 160:291)
clean_headers = ["restaurant_id", "restaurant_name", "city_code", "city_clean", "cuisine_clean", "price_inr", "price_tier", "orders_30d"]
for c_idx, h in enumerate(clean_headers, start=1):
    cleaned_grid[(159, c_idx)] = (h, None, 1)

for idx, r in enumerate(retained_rows, start=160):
    for c_idx, val in enumerate(r, start=1):
        st = 2 if c_idx in (6, 8) else 0
        cleaned_grid[(idx, c_idx)] = (val, None, st)

df_clean = pd.DataFrame(retained_rows, columns=clean_headers)

# 4. Pivots
pivots_grid = {}
# Pivot 1 in A1:H10
p1_headers = ["cuisine_clean"] + CITIES + ["Grand Total"]
for c_idx, h in enumerate(p1_headers, start=1):
    pivots_grid[(1, c_idx)] = (h, None, 1)

for r_off, cuis in enumerate(CUISINES, start=2):
    pivots_grid[(r_off, 1)] = (cuis, None, 0)
    for c_off, city in enumerate(CITIES, start=2):
        val = int(df_clean[(df_clean["cuisine_clean"] == cuis) & (df_clean["city_clean"] == city)]["orders_30d"].sum())
        c_let = col_letter(c_off)
        pivots_grid[(r_off, c_off)] = (
            val,
            f"SUMIFS(Cleaned_Data!$H$160:$H$291,Cleaned_Data!$E$160:$E$291,$A{r_off},Cleaned_Data!$D$160:$D$291,{c_let}$1)",
            2,
        )
    row_tot = int(df_clean[df_clean["cuisine_clean"] == cuis]["orders_30d"].sum())
    pivots_grid[(r_off, 8)] = (row_tot, f"SUM(B{r_off}:G{r_off})", 6)

pivots_grid[(10, 1)] = ("Grand Total", None, 1)
for c_off in range(2, 9):
    c_let = col_letter(c_off)
    col_tot = int(df_clean["orders_30d"].sum()) if c_off == 8 else int(df_clean[df_clean["city_clean"] == CITIES[c_off - 2]]["orders_30d"].sum())
    pivots_grid[(10, c_off)] = (col_tot, f"SUM({c_let}2:{c_let}9)", 6)

# Pivot 2 in A13:E22
p2_headers = ["cuisine_clean"] + TIERS + ["Grand Total"]
for c_idx, h in enumerate(p2_headers, start=1):
    pivots_grid[(13, c_idx)] = (h, None, 1)

for r_off, cuis in enumerate(CUISINES, start=14):
    pivots_grid[(r_off, 1)] = (cuis, None, 0)
    for c_off, tier in enumerate(TIERS, start=2):
        val = int(df_clean[(df_clean["cuisine_clean"] == cuis) & (df_clean["price_tier"] == tier)]["orders_30d"].sum())
        c_let = col_letter(c_off)
        pivots_grid[(r_off, c_off)] = (
            val,
            f"SUMIFS(Cleaned_Data!$H$160:$H$291,Cleaned_Data!$E$160:$E$291,$A{r_off},Cleaned_Data!$G$160:$G$291,{c_let}$13)",
            2,
        )
    row_tot = int(df_clean[df_clean["cuisine_clean"] == cuis]["orders_30d"].sum())
    pivots_grid[(r_off, 5)] = (row_tot, f"SUM(B{r_off}:D{r_off})", 6)

pivots_grid[(22, 1)] = ("Grand Total", None, 1)
for c_off in range(2, 6):
    c_let = col_letter(c_off)
    col_tot = int(df_clean["orders_30d"].sum()) if c_off == 5 else int(df_clean[df_clean["price_tier"] == TIERS[c_off - 2]]["orders_30d"].sum())
    pivots_grid[(22, c_off)] = (col_tot, f"SUM({c_let}14:{c_let}21)", 6)

# B3 Cuisine Summary in A25:F34
b3_headers = ["cuisine_clean", "listings", "total_orders", "orders_per_listing", "share_of_orders", "Matches Pivot 1?"]
for c_idx, h in enumerate(b3_headers, start=1):
    pivots_grid[(25, c_idx)] = (h, None, 1)

tot_all_orders = int(df_clean["orders_30d"].sum())
for idx, cuis in enumerate(CUISINES):
    r_num = 26 + idx
    p1_row = 2 + idx
    sub = df_clean[df_clean["cuisine_clean"] == cuis]
    n_list = int(len(sub))
    tot_ord = int(sub["orders_30d"].sum())
    opl = tot_ord / n_list
    share = tot_ord / tot_all_orders
    pivots_grid[(r_num, 1)] = (cuis, None, 0)
    pivots_grid[(r_num, 2)] = (n_list, f"COUNTIF(Cleaned_Data!$E$160:$E$291,A{r_num})", 2)
    pivots_grid[(r_num, 3)] = (tot_ord, f"SUMIF(Cleaned_Data!$E$160:$E$291,A{r_num},Cleaned_Data!$H$160:$H$291)", 2)
    pivots_grid[(r_num, 4)] = (opl, f"C{r_num}/B{r_num}", 3)
    pivots_grid[(r_num, 5)] = (share, f"C{r_num}/$C$34", 5)
    pivots_grid[(r_num, 6)] = ("Yes", f'IF(C{r_num}=H{p1_row},"Yes","No")', 0)

pivots_grid[(34, 1)] = ("Total", None, 1)
pivots_grid[(34, 2)] = (132, "SUM(B26:B33)", 6)
pivots_grid[(34, 3)] = (tot_all_orders, "SUM(C26:C33)", 6)
pivots_grid[(34, 4)] = (tot_all_orders / 132, "C34/B34", 7)
pivots_grid[(34, 5)] = (1.0, "SUM(E26:E33)", 8)
pivots_grid[(34, 6)] = ("Yes", 'IF(COUNTIF(F26:F33,"Yes")=8,"Yes","No")', 0)

# 5. Stats
stats_grid = {}
# Sorted clean block in K1:R133
for c_off, h in enumerate(clean_headers, start=11):
    stats_grid[(1, c_off)] = (h, None, 1)

df_sorted = df_clean.sort_values(["cuisine_clean", "restaurant_id"]).reset_index(drop=True)
cuisine_blocks = {}
curr_row = 2
for cuis in CUISINES:
    sub = df_sorted[df_sorted["cuisine_clean"] == cuis]
    start_r = curr_row
    for _, srow in sub.iterrows():
        for c_off, col_name in enumerate(clean_headers, start=11):
            val = srow[col_name]
            if isinstance(val, (np.integer, int)):
                val = int(val)
            st = 2 if col_name in ("price_inr", "orders_30d") else 0
            stats_grid[(curr_row, c_off)] = (val, None, st)
        curr_row += 1
    cuisine_blocks[cuis] = (start_r, curr_row - 1)

stats_headers = ["cuisine", "listings", "mean_orders", "median_orders", "stdev_pop", "stdev_to_mean", "eligible?", "stable?", "final_status"]
for c_idx, h in enumerate(stats_headers, start=1):
    stats_grid[(1, c_idx)] = (h, None, 1)

# Precompute statuses
stats_calc = {}
for cuis in CUISINES:
    vals = df_clean[df_clean["cuisine_clean"] == cuis]["orders_30d"].to_numpy()
    n = int(len(vals))
    mean_v = float(np.mean(vals))
    med_v = float(np.median(vals))
    std_p = float(np.std(vals, ddof=0))
    cv = std_p / mean_v
    elig = "Yes" if n >= 10 else "No"
    stab = "Yes" if cv <= 0.60 else "No"
    stats_calc[cuis] = {"n": n, "mean": mean_v, "median": med_v, "std_p": std_p, "cv": cv, "elig": elig, "stab": stab}

elig_stab_ranked = sorted([c for c, d in stats_calc.items() if d["elig"] == "Yes" and d["stab"] == "Yes"], key=lambda c: -stats_calc[c]["median"])
for c, d in stats_calc.items():
    if d["elig"] == "No":
        d["status"] = "Excluded: fewer than 10 listings"
    elif d["stab"] == "No":
        d["status"] = "Watch-list: volatile"
    else:
        rk = elig_stab_ranked.index(c) + 1
        d["status"] = f"Recommended {rk}" if rk <= 3 else "Eligible, not selected"

for idx, cuis in enumerate(CUISINES, start=2):
    sr, er = cuisine_blocks[cuis]
    d = stats_calc[cuis]
    stats_grid[(idx, 1)] = (cuis, None, 0)
    stats_grid[(idx, 2)] = (d["n"], f"COUNTIFS(Cleaned_Data!$E$160:$E$291,A{idx})", 2)
    stats_grid[(idx, 3)] = (d["mean"], f"AVERAGE(R{sr}:R{er})", 3)
    stats_grid[(idx, 4)] = (d["median"], f"MEDIAN(R{sr}:R{er})", 3)
    stats_grid[(idx, 5)] = (d["std_p"], f"STDEVP(R{sr}:R{er})", 3)
    stats_grid[(idx, 6)] = (d["cv"], f"E{idx}/C{idx}", 4)
    stats_grid[(idx, 7)] = (d["elig"], f'IF(B{idx}>=10,"Yes","No")', 0)
    stats_grid[(idx, 8)] = (d["stab"], f'IF(F{idx}<=0.6,"Yes","No")', 0)
    stats_grid[(idx, 9)] = (
        d["status"],
        f'IF(G{idx}="No","Excluded: fewer than 10 listings",IF(H{idx}="No","Watch-list: volatile",IF(COUNTIFS($G$2:$G$9,"Yes",$H$2:$H$9,"Yes",$D$2:$D$9,">"&D{idx})<3,"Recommended "&(COUNTIFS($G$2:$G$9,"Yes",$H$2:$H$9,"Yes",$D$2:$D$9,">"&D{idx})+1),"Eligible, not selected")))',
        0,
    )

# C3 Hypothesis Check in A12:E15
c3_headers = ["recommended_cuisine", "listings", "orders_ge_600", "empirical_probability", "verdict"]
for c_idx, h in enumerate(c3_headers, start=1):
    stats_grid[(12, c_idx)] = (h, None, 1)

for i, cuis in enumerate(elig_stab_ranked[:3], start=13):
    vals = df_clean[df_clean["cuisine_clean"] == cuis]["orders_30d"].to_numpy()
    n = int(len(vals))
    ge600 = int(np.sum(vals >= 600))
    prob = ge600 / n
    verd = "Supported" if prob >= 0.50 else "Not supported"
    stats_grid[(i, 1)] = (cuis, f'INDEX($A$2:$A$9,MATCH("Recommended {i-12}",$I$2:$I$9,0))', 0)
    stats_grid[(i, 2)] = (n, f"COUNTIFS(Cleaned_Data!$E$160:$E$291,A{i})", 2)
    stats_grid[(i, 3)] = (ge600, f'COUNTIFS(Cleaned_Data!$E$160:$E$291,A{i},Cleaned_Data!$H$160:$H$291,">=600")', 2)
    stats_grid[(i, 4)] = (prob, f"C{i}/B{i}", 4)
    stats_grid[(i, 5)] = (verd, f'IF(D{i}>=0.5,"Supported","Not supported")', 0)

# 6. Dashboard
dash_grid = {}
dash_grid[(1, 1)] = ("KPI", None, 1)
dash_grid[(1, 2)] = ("Metric", None, 1)
dash_grid[(1, 3)] = ("Value", None, 1)

rec1, rec2, rec3 = elig_stab_ranked[:3]
k3_val = int(df_clean[df_clean["cuisine_clean"].isin([rec1, rec2, rec3])]["orders_30d"].sum()) / tot_all_orders

dash_grid[(2, 1)] = ("K1", None, 0)
dash_grid[(2, 2)] = ("Total Orders (Retained Rows)", None, 0)
dash_grid[(2, 3)] = (tot_all_orders, "SUBTOTAL(9,Cleaned_Data!H160:H291)", 6)

dash_grid[(3, 1)] = ("K2", None, 0)
dash_grid[(3, 2)] = ("Retained Listings", None, 0)
dash_grid[(3, 3)] = (132, "COUNTA(Cleaned_Data!A160:A291)", 6)

dash_grid[(4, 1)] = ("K3", None, 0)
dash_grid[(4, 2)] = ("Order Share of 3 Recommended Cuisines", None, 0)
dash_grid[(4, 3)] = (
    k3_val,
    f'(SUMIF(Cleaned_Data!$E$160:$E$291,"{rec1}",Cleaned_Data!$H$160:$H$291)+SUMIF(Cleaned_Data!$E$160:$E$291,"{rec2}",Cleaned_Data!$H$160:$H$291)+SUMIF(Cleaned_Data!$E$160:$E$291,"{rec3}",Cleaned_Data!$H$160:$H$291))/C2',
    8,
)

dash_grid[(5, 1)] = ("K4", None, 0)
dash_grid[(5, 2)] = ("Median Orders of Rank 1 Cuisine", None, 0)
dash_grid[(5, 3)] = (stats_calc[rec1]["median"], 'INDEX(Stats!$D$2:$D$9,MATCH("Recommended 1",Stats!$I$2:$I$9,0))', 6)

# Chart 1 table in A7:B15 (descending total orders)
dash_grid[(7, 1)] = ("Chart 1: Cuisine", None, 1)
dash_grid[(7, 2)] = ("Total Orders", None, 1)
cuis_by_tot = sorted(CUISINES, key=lambda c: -int(df_clean[df_clean["cuisine_clean"] == c]["orders_30d"].sum()))
for idx, cuis in enumerate(cuis_by_tot, start=8):
    tot_c = int(df_clean[df_clean["cuisine_clean"] == cuis]["orders_30d"].sum())
    dash_grid[(idx, 1)] = (cuis, None, 0)
    dash_grid[(idx, 2)] = (tot_c, f"SUMIF(Cleaned_Data!$E$160:$E$291,A{idx},Cleaned_Data!$H$160:$H$291)", 2)

# Chart 2 table in D7:G10 (recommended cuisines x price tiers)
dash_grid[(7, 4)] = ("Chart 2: Recommended Cuisine", None, 1)
dash_grid[(7, 5)] = ("Budget", None, 1)
dash_grid[(7, 6)] = ("Mid", None, 1)
dash_grid[(7, 7)] = ("Premium", None, 1)
for idx, cuis in enumerate([rec1, rec2, rec3], start=8):
    dash_grid[(idx, 4)] = (cuis, None, 0)
    for c_off, tier in enumerate(TIERS, start=5):
        c_let = col_letter(c_off)
        val = int(df_clean[(df_clean["cuisine_clean"] == cuis) & (df_clean["price_tier"] == tier)]["orders_30d"].sum())
        dash_grid[(idx, c_off)] = (
            val,
            f"SUMIFS(Cleaned_Data!$H$160:$H$291,Cleaned_Data!$E$160:$E$291,$D{idx},Cleaned_Data!$G$160:$G$291,{c_let}$7)",
            2,
        )

# Slicer placeholders note in A17:B19
dash_grid[(17, 1)] = ("Slicers (Interactive in Sheets/Excel)", None, 1)
dash_grid[(18, 1)] = ("Slicer 1 Field: city_clean", None, 0)
dash_grid[(18, 2)] = ("Connected to Dashboard Pivot 1 & Pivot 2", None, 0)
dash_grid[(19, 1)] = ("Slicer 2 Field: price_tier", None, 0)
dash_grid[(19, 2)] = ("Connected to Dashboard Pivot 1 & Pivot 2", None, 0)

# Dashboard Pivot 1 copy in A21:H30 & Pivot 2 copy in A33:E42
for c_idx, h in enumerate(p1_headers, start=1):
    dash_grid[(21, c_idx)] = (h, None, 1)
for r_off, cuis in enumerate(CUISINES, start=22):
    dash_grid[(r_off, 1)] = (cuis, None, 0)
    for c_off, city in enumerate(CITIES, start=2):
        val = int(df_clean[(df_clean["cuisine_clean"] == cuis) & (df_clean["city_clean"] == city)]["orders_30d"].sum())
        c_let = col_letter(c_off)
        dash_grid[(r_off, c_off)] = (
            val,
            f"SUMIFS(Cleaned_Data!$H$160:$H$291,Cleaned_Data!$E$160:$E$291,$A{r_off},Cleaned_Data!$D$160:$D$291,{c_let}$21)",
            2,
        )
    row_tot = int(df_clean[df_clean["cuisine_clean"] == cuis]["orders_30d"].sum())
    dash_grid[(r_off, 8)] = (row_tot, f"SUM(B{r_off}:G{r_off})", 6)
dash_grid[(30, 1)] = ("Grand Total", None, 1)
for c_off in range(2, 9):
    c_let = col_letter(c_off)
    col_tot = tot_all_orders if c_off == 8 else int(df_clean[df_clean["city_clean"] == CITIES[c_off - 2]]["orders_30d"].sum())
    dash_grid[(30, c_off)] = (col_tot, f"SUM({c_let}22:{c_let}29)", 6)

for c_idx, h in enumerate(p2_headers, start=1):
    dash_grid[(33, c_idx)] = (h, None, 1)
for r_off, cuis in enumerate(CUISINES, start=34):
    dash_grid[(r_off, 1)] = (cuis, None, 0)
    for c_off, tier in enumerate(TIERS, start=2):
        val = int(df_clean[(df_clean["cuisine_clean"] == cuis) & (df_clean["price_tier"] == tier)]["orders_30d"].sum())
        c_let = col_letter(c_off)
        dash_grid[(r_off, c_off)] = (
            val,
            f"SUMIFS(Cleaned_Data!$H$160:$H$291,Cleaned_Data!$E$160:$E$291,$A{r_off},Cleaned_Data!$G$160:$G$291,{c_let}$33)",
            2,
        )
    row_tot = int(df_clean[df_clean["cuisine_clean"] == cuis]["orders_30d"].sum())
    dash_grid[(r_off, 5)] = (row_tot, f"SUM(B{r_off}:D{r_off})", 6)
dash_grid[(42, 1)] = ("Grand Total", None, 1)
for c_off in range(2, 6):
    c_let = col_letter(c_off)
    col_tot = tot_all_orders if c_off == 5 else int(df_clean[df_clean["price_tier"] == TIERS[c_off - 2]]["orders_30d"].sum())
    dash_grid[(42, c_off)] = (col_tot, f"SUM({c_let}34:{c_let}41)", 6)

sheets = [
    ("Raw_Data", raw_grid, {1: 14, 2: 24, 3: 11, 4: 13, 5: 15, 6: 14, 7: 12}),
    ("Lookups", lookups_grid, {1: 16, 2: 15, 4: 11, 5: 13, 7: 12, 8: 10, 9: 16}),
    ("Cleaned_Data", cleaned_grid, {1: 14, 2: 24, 3: 11, 4: 13, 5: 15, 6: 14, 7: 12, 8: 12, 9: 15, 10: 13, 11: 12, 12: 12, 13: 11}),
    ("Pivots", pivots_grid, {1: 16, 2: 12, 3: 12, 4: 18, 5: 16, 6: 18, 7: 10, 8: 13}),
    ("Stats", stats_grid, {1: 20, 2: 11, 3: 14, 4: 15, 5: 14, 6: 15, 7: 11, 8: 10, 9: 32, 11: 14, 12: 24, 13: 11, 14: 13, 15: 15, 16: 11, 17: 12, 18: 12}),
    ("Dashboard", dash_grid, {1: 26, 2: 36, 3: 14, 4: 28, 5: 12, 6: 12, 7: 12, 8: 13}),
]

content_types = [
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>',
    '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">',
    '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>',
    '<Default Extension="xml" ContentType="application/xml"/>',
    '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>',
    '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>',
]
for i in range(1, len(sheets) + 1):
    content_types.append(
        f'<Override PartName="/xl/worksheets/sheet{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
    )
content_types.append("</Types>")

root_rels = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
    '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
    "</Relationships>"
)

wb_sheets_xml = "".join(
    f'<sheet name="{escape(name)}" sheetId="{i}" r:id="rId{i}"/>'
    for i, (name, _, _) in enumerate(sheets, start=1)
)
workbook_xml = (
    '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
    '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
    'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
    f"<sheets>{wb_sheets_xml}</sheets>"
    "</workbook>"
)

wb_rels = ['<?xml version="1.0" encoding="UTF-8" standalone="yes"?>', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
for i in range(1, len(sheets) + 1):
    wb_rels.append(
        f'<Relationship Id="rId{i}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet{i}.xml"/>'
    )
wb_rels.append(
    f'<Relationship Id="rId{len(sheets)+1}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
)
wb_rels.append("</Relationships>")

with zipfile.ZipFile(OUT_XLSX, "w", compression=zipfile.ZIP_DEFLATED) as zf:
    zf.writestr("[Content_Types].xml", "".join(content_types))
    zf.writestr("_rels/.rels", root_rels)
    zf.writestr("xl/workbook.xml", workbook_xml)
    zf.writestr("xl/_rels/workbook.xml.rels", "".join(wb_rels))
    zf.writestr("xl/styles.xml", STYLES_XML)
    for i, (_, grid, widths) in enumerate(sheets, start=1):
        zf.writestr(f"xl/worksheets/sheet{i}.xml", build_sheet_xml(grid, widths))

print("Successfully built:", OUT_XLSX)
print("Tabs:", [s[0] for s in sheets])
print("Stats summary:")
for c in CUISINES:
    d = stats_calc[c]
    print(f"  {c:13s} n={d['n']:2d} mean={d['mean']:6.2f} med={d['median']:5.1f} std_p={d['std_p']:6.2f} cv={d['cv']:.4f} elig={d['elig']} stab={d['stab']} -> {d['status']}")
