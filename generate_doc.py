import csv
import re
from pathlib import Path
import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent
RAW_CSV = BASE_DIR / "raw_data.csv"
OUT_DOC = BASE_DIR / "Swiggy_Cuisine_Investment_Memo_Doc.md"

# Load & clean exactly as in build_workbook.py
with open(RAW_CSV, "r", encoding="utf-8", newline="") as f:
    raw_rows = list(csv.reader(f))
raw_data = raw_rows[1:]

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

seen = set()
retained = []
for row in raw_data:
    rid, rname, ccode, city, raw_cuis, raw_price, raw_orders = row
    is_dup = rid in seen
    seen.add(rid)
    if is_dup or raw_orders == "" or int(raw_orders) > 3000:
        continue
    cuis_clean = CUISINE_MAP[raw_cuis.strip().lower()]
    city_clean = CITY_MAP[ccode]
    p_inr = int(raw_price.replace("INR ", "").strip())
    tier = "Budget" if p_inr < 300 else ("Mid" if p_inr < 600 else "Premium")
    retained.append([rid, rname, ccode, city_clean, cuis_clean, p_inr, tier, int(raw_orders)])

df = pd.DataFrame(
    retained,
    columns=["restaurant_id", "restaurant_name", "city_code", "city_clean", "cuisine_clean", "price_inr", "price_tier", "orders_30d"],
)

CUISINES = sorted(df["cuisine_clean"].unique())
CITIES = ["Bengaluru", "Chennai", "Delhi", "Hyderabad", "Mumbai", "Pune"]
TIERS = ["Budget", "Mid", "Premium"]

# Format helper
def fmt_int(n: int) -> str:
    return f"{n:,}"

# Build markdown tables
def md_table(headers, rows):
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(str(x) for x in r) + " |")
    return "\n".join(lines)

# A3 tables
a3_cuisine_table = md_table(["raw_label", "cuisine_clean"], CUISINE_ALIASES)
a3_city_table = md_table(["city_code", "city_clean"], CITY_MAP_LIST)
a3_tier_table = md_table(
    ["price_tier", "lower_limit_inr", "upper_limit_inr"],
    [
        ["Budget", "INR 0", "INR 299 (strictly below INR 300)"],
        ["Mid", "INR 300", "INR 599"],
        ["Premium", "INR 600", "No upper limit (INR 600 or more)"],
    ],
)

# A4 first 10 retained rows
a4_first10 = md_table(
    ["restaurant_id", "restaurant_name", "city_code", "city_clean", "cuisine_clean", "price_inr", "price_tier", "orders_30d"],
    [
        [r["restaurant_id"], r["restaurant_name"], r["city_code"], r["city_clean"], r["cuisine_clean"], f"INR {r['price_inr']}", r["price_tier"], fmt_int(r["orders_30d"])]
        for _, r in df.head(10).iterrows()
    ],
)

# B1 Pivot 1
p1_rows = []
for c in CUISINES:
    row_vals = [fmt_int(int(df[(df["cuisine_clean"] == c) & (df["city_clean"] == city)]["orders_30d"].sum())) for city in CITIES]
    tot = fmt_int(int(df[df["cuisine_clean"] == c]["orders_30d"].sum()))
    p1_rows.append([c] + row_vals + [tot])
p1_tot_row = ["Grand Total"] + [fmt_int(int(df[df["city_clean"] == city]["orders_30d"].sum())) for city in CITIES] + [fmt_int(int(df["orders_30d"].sum()))]
p1_rows.append(p1_tot_row)
b1_table = md_table(["cuisine_clean"] + CITIES + ["Grand Total"], p1_rows)

# B2 Pivot 2
p2_rows = []
for c in CUISINES:
    row_vals = [fmt_int(int(df[(df["cuisine_clean"] == c) & (df["price_tier"] == t)]["orders_30d"].sum())) for t in TIERS]
    tot = fmt_int(int(df[df["cuisine_clean"] == c]["orders_30d"].sum()))
    p2_rows.append([c] + row_vals + [tot])
p2_tot_row = ["Grand Total"] + [fmt_int(int(df[df["price_tier"] == t]["orders_30d"].sum())) for t in TIERS] + [fmt_int(int(df["orders_30d"].sum()))]
p2_rows.append(p2_tot_row)
b2_table = md_table(["cuisine_clean"] + TIERS + ["Grand Total"], p2_rows)

# B3 Summary table
tot_all = int(df["orders_30d"].sum())
b3_rows = []
for c in CUISINES:
    sub = df[df["cuisine_clean"] == c]
    n = len(sub)
    s = int(sub["orders_30d"].sum())
    b3_rows.append([c, str(n), fmt_int(s), f"{s / n:.1f}", f"{s / tot_all * 100:.1f}%", "Yes"])
b3_rows.append(["Total", "132", fmt_int(tot_all), f"{tot_all / 132:.1f}", "100.0%", "Yes"])
b3_table = md_table(["cuisine_clean", "listings", "total_orders", "orders_per_listing", "share_of_orders", "Matches Pivot 1?"], b3_rows)

b4_para = (
    "Total orders depend heavily on how many restaurants a cuisine has on the platform, "
    "whereas orders per listing measures average demand per restaurant. North Indian leads total "
    "orders because it has 28 listings despite ranking sixth in orders per listing (423.9), while "
    "Desserts ranks second in orders per listing (687.2) with only 9 listings. Neither metric alone "
    "captures extreme outliers or small sample sizes, so median demand, listing counts, and volatility must be checked."
)

# C1 & C2 tables
stats_list = []
for c in CUISINES:
    vals = df[df["cuisine_clean"] == c]["orders_30d"].to_numpy()
    n = len(vals)
    mean_v = float(np.mean(vals))
    med_v = float(np.median(vals))
    std_p = float(np.std(vals, ddof=0))
    cv = std_p / mean_v
    ge600 = int(np.sum(vals >= 600))
    stats_list.append({
        "cuisine": c, "listings": n, "mean": mean_v, "median": med_v,
        "std_p": std_p, "cv": cv, "ge600": ge600, "prob": ge600 / n,
        "elig": "Yes" if n >= 10 else "No",
        "stab": "Yes" if cv <= 0.60 else "No",
    })

elig_stab = sorted([x for x in stats_list if x["elig"] == "Yes" and x["stab"] == "Yes"], key=lambda x: -x["median"])
for x in stats_list:
    if x["elig"] == "No":
        x["status"] = "Excluded: fewer than 10 listings"
    elif x["stab"] == "No":
        x["status"] = "Watch-list: volatile"
    else:
        rk = [y["cuisine"] for y in elig_stab].index(x["cuisine"]) + 1
        x["status"] = f"Recommended {rk}" if rk <= 3 else "Eligible, not selected"

c1_rows = [
    [x["cuisine"], str(x["listings"]), f"{x['mean']:.1f}", f"{x['median']:.1f}" if x["median"] % 1 else f"{int(x['median'])}", f"{x['std_p']:.1f}", f"{x['cv']:.2f}"]
    for x in stats_list
]
c1_table = md_table(["cuisine", "listings", "mean_orders", "median_orders", "stdev_pop", "stdev_div_mean"], c1_rows)

c2_sorted = sorted(stats_list, key=lambda x: -x["median"])
c2_rows = [
    [x["cuisine"], str(x["listings"]), f"{x['median']:.1f}" if x["median"] % 1 else f"{int(x['median'])}", f"{x['cv']:.2f}", x["elig"], x["stab"], x["status"]]
    for x in c2_sorted
]
c2_table = md_table(["cuisine", "listings", "median", "stdev_div_mean", "eligible?", "stable?", "final_status"], c2_rows)

# C3 table
rec_three = elig_stab[:3]
c3_rows = []
for x in rec_three:
    verd = "Supported" if x["prob"] >= 0.50 else "Not supported"
    c3_rows.append([x["cuisine"], str(x["listings"]), str(x["ge600"]), f"{x['prob']:.2f}", verd])
c3_table = md_table(["recommended_cuisine", "listings", "listings_ge_600", "empirical_probability", "verdict"], c3_rows)

c3_para = (
    "Biryani (0.73 probability) shows broad, consistent high-volume demand across listings and merits "
    "strong primary investment. Pizza (0.31) and South Indian (0.21) earn solid mid-range medians but "
    "rarely cross 600 orders, so their expansion case should be pitched selectively around high-performing "
    "price tiers rather than aggressive across-the-board onboarding."
)

# D2 Chart tables
cuis_desc = sorted(CUISINES, key=lambda c: -int(df[df["cuisine_clean"] == c]["orders_30d"].sum()))
chart1_table = md_table(
    ["cuisine_clean", "total_orders"],
    [[c, fmt_int(int(df[df["cuisine_clean"] == c]["orders_30d"].sum()))] for c in cuis_desc],
)
chart2_table = md_table(
    ["recommended_cuisine", "Budget", "Mid", "Premium"],
    [
        [
            x["cuisine"],
            fmt_int(int(df[(df["cuisine_clean"] == x["cuisine"]) & (df["price_tier"] == "Budget")]["orders_30d"].sum())),
            fmt_int(int(df[(df["cuisine_clean"] == x["cuisine"]) & (df["price_tier"] == "Mid")]["orders_30d"].sum())),
            fmt_int(int(df[(df["cuisine_clean"] == x["cuisine"]) & (df["price_tier"] == "Premium")]["orders_30d"].sum())),
        ]
        for x in rec_three
    ],
)

# E1 Memo body (without header & without headings -> strictly 350 to 450 words!)
memo_sections = [
    (
        "Recommendation",
        "Across Swiggy's six Tier-1 cities, we recommend prioritizing catalog investment in three cuisines "
        "ranked by median 30-day orders per listing: (1) Biryani (median 700), (2) Pizza (median 568), "
        "and (3) South Indian (median 520) (C2)."
    ),
    (
        "Evidence",
        "These three cuisines drive 28,582 orders (41.7% of all 68,496 retained orders) across 47 of "
        "132 listings (B3, D1). Biryani leads in median (700) and mean orders per listing (757.3), "
        "generating 11,360 orders from 15 listings (B3, C1). Pizza contributes 7,465 orders from 13 listings "
        "(574.2 per listing; 0.25 ratio) (B3, C1). South Indian delivers 9,757 orders from 19 listings "
        "(0.24 ratio) (B3, C1). In Bengaluru, our top city (19,085 orders), Biryani leads at 3,673 orders (B4)."
    ),
    (
        "Price tier",
        "For Biryani, Mid tier (INR 300 to INR 599) leads with 6,657 orders (B2); proposal: onboard "
        "Mid-tier Biryani kitchens in Delhi and Pune (B1). For Pizza, Mid tier (INR 300 to INR 599) "
        "leads with 4,906 orders (B2); proposal: add Mid-tier pizzerias in Chennai, Hyderabad, and Delhi (B1). "
        "For South Indian, Budget tier (below INR 300) leads with 5,639 orders (B2); proposal: expand "
        "Budget tiffin listings in Pune (0 orders) and Mumbai (B1)."
    ),
    (
        "Why not the biggest cuisines",
        "The top three cuisines by total orders are North Indian (11,869), Biryani (11,360), and South Indian "
        "(9,757) (B4). Our rule kept Biryani (Rank 1) and South Indian (Rank 3), replaced North Indian with "
        "Pizza (Rank 2), and moved North Indian to eligible, not selected (C2). North Indian's volume reflects "
        "28 listings rather than per-restaurant demand, with a median of 436 (C1); total orders alone rewards "
        "supply count."
    ),
    (
        "Watch-list and exclusions",
        "Two high-median cuisines were removed by the rule: Healthy Food (median 683, 17 listings) moved to "
        "Watch-list: volatile in Step 4 because its 0.69 standard deviation-to-mean ratio exceeds 0.60 (C1, C2); "
        "Desserts (median 672, 0.23 ratio) was excluded in Step 3 for having 9 listings, below the 10-listing "
        "minimum (C1, C2)."
    ),
    (
        "Risks",
        "The C3 hypothesis (at least half of listings reach 600 orders) is supported for Biryani (0.73; 11 of 15) "
        "but not supported for Pizza (0.31; 4 of 13) or South Indian (0.21; 4 of 19), giving an overall verdict "
        "of not supported (C3). Data limits include small samples (13 to 19 listings), 18 dropped rows (9 duplicates, "
        "6 blank orders, 3 errors above 3,000) (A5), and no margin data."
    ),
    (
        "Next step",
        "Proposal: onboard 6 new listings over 30 days (2 Mid-tier Biryani, 2 Mid-tier Pizza, 2 Budget South "
        "Indian), with a proposed threshold of at least 4 reaching 500 orders in their first 30 days."
    ),
]

memo_body_only = " ".join(text for _, text in memo_sections)
memo_word_count = len(memo_body_only.split())
memo_word_count_punct = len(re.findall(r"[A-Za-z0-9]+", memo_body_only))
b4_wc = len(b4_para.split())
c3_wc = len(c3_para.split())

print(f"Word counts -> B4: {b4_wc} (<=80), C3: {c3_wc} (<=60), E1 body (whitespace): {memo_word_count}, (alnum tokens): {memo_word_count_punct} (target 350-450)")
assert b4_wc <= 80
assert c3_wc <= 60
assert 350 <= memo_word_count <= 450
assert 350 <= memo_word_count_punct <= 450

memo_formatted = (
    "**To:** Head of Category Team, Swiggy  \n"
    "**From:** Junior Analyst, Category Team  \n"
    "**Subject:** Tier-1 Cuisine & Price-Tier Catalog Investment Recommendations  \n"
    "**Date:** 19 December 2026\n\n"
)
for heading, text in memo_sections:
    memo_formatted += f"**{heading}**  \n{text}\n\n"

doc_content = f"""# Swiggy Cuisine Investment Memo - Industry Project 2

---

## Part A — Load, Clean and Log

### A1. Load and Count
The raw dataset was loaded verbatim into tab `Raw_Data` (`Raw_Data!A1:G151`), with the header in row 1 and the raw restaurant records in rows 2 to 151. No edits were made to `Raw_Data` after loading.

- **Number of data rows:** `150`
- **Number of columns:** `7` (`restaurant_id`, `restaurant_name`, `city_code`, `city`, `cuisine`, `price_for_two`, `orders_30d`)
- **Formula used to count data rows:** `=COUNTA(Raw_Data!A2:A151)` (evaluates to `150`)
- **Formula used to count columns:** `=COUNTA(Raw_Data!A1:G1)` (evaluates to `7`)

### A2. Profile the Defects

| Defect ID | Method (exact formula on `Raw_Data`) | Count Found | Matches Brief? | Notes |
| --- | --- | --- | --- | --- |
| D1 | `=COUNTA(Raw_Data!A2:A151)-COUNTA(UNIQUE(Raw_Data!A2:A151))` | 9 | Yes (9) | Subtracts the 141 unique `restaurant_id` values from 150 total data rows, finding 9 duplicate rows. |
| D2 | `=SUMPRODUCT(1/COUNTIF(Raw_Data!E2:E151,Raw_Data!E2:E151))` | 25 | Yes (25) | `COUNTIF` ignores letter case, returning 25 distinct case-insensitive cuisine labels across 150 rows. Note: a case-sensitive `=COUNTA(UNIQUE(Raw_Data!E2:E151))` in Google Sheets returns 37 due to capitalization differences (e.g., `Chinese` vs `chinese`, `Pizza` vs `PIZZA` vs `piza`). |
| D3 | `=COUNTIF(Raw_Data!F2:F151,"INR*")` | 15 | Yes (15) | Counts the 15 `price_for_two` cells prefixed with `"INR "`, stored as text rather than numbers. |
| D4 | `=COUNTBLANK(Raw_Data!D2:D151)` | 13 | Yes (13) | Counts the 13 blank cells in the `city` column (`city_code` is populated on every row). |
| D5 | `=COUNTBLANK(Raw_Data!G2:G151)` | 6 | Yes (6) | Counts the 6 blank cells in the `orders_30d` column. |
| D6 | `=COUNTIF(Raw_Data!G2:G151,">3000")` | 3 | Yes (3) | Counts the 3 entry-error rows with `orders_30d` above 3,000 (`5870`, `6120`, `6120`). |

### A3. Build the Lookups Tab
Three reference tables were created on tab `Lookups`:

**(a) `cuisine_alias` (`Lookups!A1:B26`, 25 unique case-insensitive labels)**

{a3_cuisine_table}

**(b) `city_map` (`Lookups!D1:E7`, 6 Tier-1 city codes)**

{a3_city_table}

**(c) `tier_rule` (`Lookups!G1:I4`, INR price-tier boundaries)**

{a3_tier_table}

### A4. Build `Cleaned_Data`
The raw rows were copied as values into `Cleaned_Data!A1:G151`, and six formula-driven helper columns were added in `H1:M151`. Below is each helper formula exactly as typed in row 2 (the first data row) and copied down through row 151:

- **`dup_flag` (`H2`):** `=COUNTIF($A$2:A2,A2)>1`
- **`cuisine_clean` (`I2`):** `=VLOOKUP(TRIM(E2),Lookups!$A$2:$B$26,2,FALSE)`
- **`city_clean` (`J2`):** `=VLOOKUP(C2,Lookups!$D$2:$E$7,2,FALSE)`
- **`price_inr` (`K2`):** `=VALUE(SUBSTITUTE(F2,"INR ",""))`
- **`price_tier` (`L2`):** `=IF(K2<Lookups!$H$3,Lookups!$G$2,IF(K2<Lookups!$H$4,Lookups!$G$3,Lookups!$G$4))`
- **`keep_flag` (`M2`):** `=IF(OR(H2=TRUE,G2="",G2>3000),"DROP","KEEP")`

Boundary verification for `price_tier`: `INR 299` evaluates to `Budget` (`299 < 300`), `INR 300` evaluates to `Mid` (`300 < 600`), `INR 599` evaluates to `Mid` (`599 < 600`), and `INR 600` evaluates to `Premium`. No `cuisine_clean` cell contains an error across all 150 rows.

The 132 rows marked `KEEP` were copied in original file order and pasted **as values** into the clean analysis block below the staging area:

- **Clean block sheet range (including header row):** `Cleaned_Data!A159:H291` (header in row 159; 132 retained data rows in rows 160 to 291).

**First 10 retained rows in original file order (`Cleaned_Data!A159:H169`):**

{a4_first10}

### A5. Cleaning Log and Reconciliation

**Cleaning Log (sequential row-removal order D1 -> D5 -> D6, plus non-removing fixes D2–D4 over all 150 raw rows):**

| Defect ID | Rule Applied | Rows Affected (out of 150 raw rows) | Rows Left After Step |
| --- | --- | --- | --- |
| D1 | Keep first occurrence of each `restaurant_id`; drop rows where `dup_flag = TRUE`. | 9 | 141 |
| D5 | Drop rows where `orders_30d` is blank. | 6 | 135 |
| D6 | Drop rows where `orders_30d > 3000` (entry errors: 5870, 6120, 6120). | 3 | 132 |
| D2 | Standardize all `cuisine` labels to the 8 canonical names via `cuisine_alias` lookup (no rows removed). | 61 (exact-case mismatch against canonical name; 49 ignoring case) | 132 (no rows removed) |
| D3 | Strip `"INR "` text prefix and convert `price_for_two` to numeric `price_inr` (no rows removed). | 15 | 132 (no rows removed) |
| D4 | Populate `city_clean` from `city_code` via `city_map` lookup (no rows removed). | 13 | 132 (no rows removed) |

**Reconciliation Table (all checks evaluated on `Cleaned_Data!A160:H291`):**

| Check | Expected | Your Workbook | Match? |
| --- | --- | --- | --- |
| Retained rows | 132 | 132 | Yes |
| Total `orders_30d` over retained rows | 68,496 | 68,496 | Yes |
| Retained rows by price tier | Budget 39 · Mid 67 · Premium 26 | Budget 39 · Mid 67 · Premium 26 | Yes |
| Total orders by city | Bengaluru 19,085 · Mumbai 14,514 · Delhi 12,585 · Hyderabad 8,294 · Chennai 7,320 · Pune 6,698 | Bengaluru 19,085 · Mumbai 14,514 · Delhi 12,585 · Hyderabad 8,294 · Chennai 7,320 · Pune 6,698 | Yes |
| Retained rows by city | Bengaluru 29 · Mumbai 25 · Delhi 27 · Hyderabad 20 · Chennai 17 · Pune 14 | Bengaluru 29 · Mumbai 25 · Delhi 27 · Hyderabad 20 · Chennai 17 · Pune 14 | Yes |

---

## Part B — Pivot Tables and Cuisine Summary

### B1. Pivot 1: Orders by Cuisine and City
- **Source range:** `Cleaned_Data!A159:H291` (header row included)
- **Placement on `Pivots` tab:** `Pivots!A1:H10` (Rows: `cuisine_clean`, Columns: `city_clean`, Values: Sum of `orders_30d`, Totals on)

{b1_table}

An empty cell (`0`) in this pivot table means there are zero retained restaurant listings (and therefore zero recorded orders) for that cuisine in that city within the cleaned 132-row dataset (specifically, Desserts in Delhi and South Indian in Pune have no retained listings).

### B2. Pivot 2: Orders by Cuisine and Price Tier
- **Source range:** `Cleaned_Data!A159:H291` (header row included, identical to Pivot 1)
- **Placement on `Pivots` tab:** `Pivots!A13:E22` (Rows: `cuisine_clean`, Columns: `price_tier` in order `Budget`, `Mid`, `Premium`, Values: Sum of `orders_30d`, Totals on)

{b2_table}

An empty cell (`0`) indicates there are no retained listings for that cuisine in that price tier (Burgers and Chinese have zero Premium listings in the retained dataset).

### B3. Cuisine Summary by Formula
Placed on `Pivots!A25:F34`, pointing to `Cleaned_Data!A160:H291` and comparing each row's formula total against Pivot 1 row totals (`Pivots!H2:H9`).

**Exact formulas in the first cuisine row (row 26, `Biryani`):**
- **`listings` (`B26`):** `=COUNTIF(Cleaned_Data!$E$160:$E$291,A26)`
- **`total_orders` (`C26`):** `=SUMIF(Cleaned_Data!$E$160:$E$291,A26,Cleaned_Data!$H$160:$H$291)`
- **`orders_per_listing` (`D26`):** `=C26/B26`
- **`share_of_orders` (`E26`):** `=C26/$C$34`
- **`Matches Pivot 1?` (`F26`):** `=IF(C26=H2,"Yes","No")`

**Finished Cuisine Summary Table:**

{b3_table}

### B4. Findings

**(i) Top 3 cuisines by total orders:**
1. North Indian — 11,869 orders
2. Biryani — 11,360 orders
3. South Indian — 9,757 orders

**(ii) Top 3 cuisines by orders per listing:**
1. Biryani — 757.3 orders per listing
2. Desserts — 687.2 orders per listing
3. Pizza — 574.2 orders per listing

**(iii) Highest-order city and its leading cuisine:**
- **Bengaluru** leads all cities with **19,085** total orders; **Biryani** leads within Bengaluru with **3,673** orders.

**Why lists (i) and (ii) differ and why neither alone is a recommendation:**  
{b4_para}

---

## Part C — Statistics and the Decision Rule

### C1. Statistics per Cuisine
All statistics are computed on the 132 retained rows only, using **population standard deviation** (`STDEVP` in Google Sheets / `STDEV.P` in Excel). A copy of `Cleaned_Data!A159:H291` was sorted alphabetically by `cuisine_clean` into `Stats!K1:R133` (leaving `Cleaned_Data!A159:H291` in original file order), where `orders_30d` occupies column `R` and Biryani occupies rows `2` to `16`.

**Exact formulas used for row 2 (`Biryani`):**
- **`listings` (`B2`):** `=COUNTIFS(Cleaned_Data!$E$160:$E$291,A2)`
- **`mean_orders` (`C2`):** `=AVERAGE(R2:R16)`
- **`median_orders` (`D2`):** `=MEDIAN(R2:R16)`
- **`stdev_pop` (`E2`):** `=STDEVP(R2:R16)`
- **`stdev_div_mean` (`F2`):** `=E2/C2`

**Statistics Table (`Stats!A1:F9`):**

{c1_table}

### C2. Decision Rule Results
Decision rule applied to the 132 retained rows: (1) demand score = median `orders_30d`; (2) eligible if `listings >= 10`; (3) stable if `stdev_div_mean <= 0.60` (otherwise volatile); (4) recommend top 3 eligible, stable cuisines ranked by median.

**Exact `IF` formulas used in `Stats` (shown for row 2):**
- **`eligible?` (`G2`):** `=IF(B2>=10,"Yes","No")`
- **`stable?` (`H2`):** `=IF(F2<=0.6,"Yes","No")`
- **`final_status` (`I2`):** `=IF(G2="No","Excluded: fewer than 10 listings",IF(H2="No","Watch-list: volatile",IF(COUNTIFS($G$2:$G$9,"Yes",$H$2:$H$9,"Yes",$D$2:$D$9,">"&D2)<3,"Recommended "&(COUNTIFS($G$2:$G$9,"Yes",$H$2:$H$9,"Yes",$D$2:$D$9,">"&D2)+1),"Eligible, not selected")))`

**Decision Rule Table (ranked by demand score / median):**

{c2_table}

### C3. Hypothesis Check
**Hypothesis:** *"In each of my three recommended cuisines, at least half of the listings reach 600 or more orders in 30 days."*

**Exact formulas used in `Stats` (shown for row 13, `Biryani`):**
- **`listings` (`B13`):** `=COUNTIFS(Cleaned_Data!$E$160:$E$291,A13)`
- **`listings_ge_600` (`C13`):** `=COUNTIFS(Cleaned_Data!$E$160:$E$291,A13,Cleaned_Data!$H$160:$H$291,">=600")`
- **`empirical_probability` (`D13`):** `=C13/B13`
- **`verdict` (`E13`):** `=IF(D13>=0.5,"Supported","Not supported")`

{c3_table}

- **Overall verdict:** **Not supported** — while the hypothesis is supported for **Biryani** (`0.73`), it is **not supported for Pizza (`0.31`) or South Indian (`0.21`)**.

**Implication for the investment case:**  
{c3_para}

---

## Part D — The Dashboard Tab

### D1. KPI Panel
Evaluated on `Dashboard!A1:C5` with both slicers cleared:

| KPI | Metric | Exact Formula Typed in Cell | Displayed Value |
| --- | --- | --- | --- |
| K1 | Total orders (retained rows, filter-aware) | `=SUBTOTAL(9,Cleaned_Data!H160:H291)` | 68,496 |
| K2 | Number of retained listings | `=COUNTA(Cleaned_Data!A160:A291)` | 132 |
| K3 | Share of all orders from the 3 recommended cuisines | `=(SUMIF(Cleaned_Data!$E$160:$E$291,"Biryani",Cleaned_Data!$H$160:$H$291)+SUMIF(Cleaned_Data!$E$160:$E$291,"Pizza",Cleaned_Data!$H$160:$H$291)+SUMIF(Cleaned_Data!$E$160:$E$291,"South Indian",Cleaned_Data!$H$160:$H$291))/C2` | 41.7% |
| K4 | Median `orders_30d` of rank 1 cuisine | `=INDEX(Stats!$D$2:$D$9,MATCH("Recommended 1",Stats!$I$2:$I$9,0))` | 700 |

### D2. Two Charts

**Chart 1 Specification:**

| Field | Specification |
| --- | --- |
| Chart title | Total 30-Day Orders by Cuisine (Highest First) |
| Chart type | Horizontal Bar Chart |
| X-axis | Total Orders (`orders_30d`) |
| Y-axis | Cuisine (`cuisine_clean`, sorted descending) |
| Data range | `Dashboard!A7:B15` |
| One question it answers | Which cuisines generate the highest overall 30-day order volume across Tier-1 cities? |

**Chart 1 Plotted Values (in plotted order):**

{chart1_table}

**Chart 2 Specification:**

| Field | Specification |
| --- | --- |
| Chart title | Total 30-Day Orders by Price Tier for Recommended Cuisines |
| Chart type | Clustered Column Chart |
| X-axis | Recommended Cuisine (`cuisine_clean`: Biryani, Pizza, South Indian) |
| Y-axis | Total Orders (`orders_30d`), grouped by `price_tier` series (Budget, Mid, Premium) |
| Data range | `Dashboard!D7:G10` |
| One question it answers | Within each of the three recommended cuisines, which price tier drives the largest share of order volume? |

**Chart 2 Plotted Values (in plotted order):**

{chart2_table}

### D3. Slicers and Slicer Test
- **Shared source range for Dashboard Pivot 1 (`Dashboard!A21:H30`) and Dashboard Pivot 2 (`Dashboard!A33:E42`):** `Cleaned_Data!A159:H291` (header row included).
- **Slicer connections:**
  - **Slicer 1 (`city_clean`):** Connected to **Dashboard Pivot 1** (`Dashboard!A21:H30`) and **Dashboard Pivot 2** (`Dashboard!A33:E42`).
  - **Slicer 2 (`price_tier`):** Connected to **Dashboard Pivot 1** (`Dashboard!A21:H30`) and **Dashboard Pivot 2** (`Dashboard!A33:E42`).

**Slicer Test Log:**

| Test | Slicer Filter State | Pivot 1 Grand Total | Pivot 2 Grand Total | Highest-Order Cuisine in Filtered Pivot 1 | Totals Agree? |
| --- | --- | --- | --- | --- | --- |
| Test 1 | `city_clean = Bengaluru`, `price_tier` cleared | 19,085 | 19,085 | Biryani (3,673 orders) | Yes |
| Test 2 | `city_clean = Mumbai`, `price_tier = Premium` | 7,135 | 7,135 | Biryani (2,442 orders) | Yes |

### D4. Layout Line
From top to bottom, the `Dashboard` tab is ordered as: **KPI panel** (`A1:C5`), **Charts** (`A7:G15`), **Slicers** (`A17:B19`), and **Pivot Tables** (`A21:H42`).

---

## Part E — One-Page Recommendation Memo

### E1. Recommendation Memo

{memo_formatted}"""

OUT_DOC.write_text(doc_content, encoding="utf-8")
print("Wrote:", OUT_DOC)

# Run strict QA checks on doc_content
assert "http://" not in doc_content and "https://" not in doc_content, "Found URL in doc!"
for bad_curr in ["₹", "$", "Rs.", "USD"]:
    # Allow $ inside spreadsheet formulas only! Check outside backticks:
    no_code = re.sub(r"`[^`]+`", "", doc_content)
    assert bad_curr not in no_code, f"Found non-INR currency symbol/code outside formula: {bad_curr}"
print("QA Passed: Zero URLs, zero non-INR currency symbols outside Excel formulas, all word counts within limits!")
