# Swiggy Cuisine Investment Memo - Industry Project 2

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

| raw_label | cuisine_clean |
| --- | --- |
| biriyani | Biryani |
| biryani | Biryani |
| briyani | Biryani |
| burger | Burgers |
| burgers | Burgers |
| burgrs | Burgers |
| chineese | Chinese |
| chinese | Chinese |
| chinese food | Chinese |
| deserts | Desserts |
| dessert | Desserts |
| desserts | Desserts |
| health food | Healthy Food |
| healthy | Healthy Food |
| healthy food | Healthy Food |
| n. indian | North Indian |
| north indian | North Indian |
| north-indian | North Indian |
| nth indian | North Indian |
| piza | Pizza |
| pizza | Pizza |
| pizzas | Pizza |
| s. indian | South Indian |
| south indian | South Indian |
| south-indian | South Indian |

**(b) `city_map` (`Lookups!D1:E7`, 6 Tier-1 city codes)**

| city_code | city_clean |
| --- | --- |
| BLR | Bengaluru |
| CHE | Chennai |
| DEL | Delhi |
| HYD | Hyderabad |
| MUM | Mumbai |
| PUN | Pune |

**(c) `tier_rule` (`Lookups!G1:I4`, INR price-tier boundaries)**

| price_tier | lower_limit_inr | upper_limit_inr |
| --- | --- | --- |
| Budget | INR 0 | INR 299 (strictly below INR 300) |
| Mid | INR 300 | INR 599 |
| Premium | INR 600 | No upper limit (INR 600 or more) |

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

| restaurant_id | restaurant_name | city_code | city_clean | cuisine_clean | price_inr | price_tier | orders_30d |
| --- | --- | --- | --- | --- | --- | --- | --- |
| DEL-001 | Udupi Tiffin | DEL | Delhi | South Indian | INR 230 | Budget | 597 |
| BLR-001 | Toasty Burger Joint | BLR | Bengaluru | Burgers | INR 200 | Budget | 870 |
| DEL-002 | Dragon Wok | DEL | Delhi | Chinese | INR 350 | Mid | 344 |
| DEL-003 | Punjabi Court | DEL | Delhi | North Indian | INR 580 | Mid | 319 |
| BLR-002 | Crust Pizzeria | BLR | Bengaluru | Pizza | INR 1050 | Premium | 584 |
| CHE-001 | Madras Tiffin | CHE | Chennai | South Indian | INR 540 | Mid | 463 |
| DEL-004 | Green Bowl | DEL | Delhi | Healthy Food | INR 450 | Mid | 111 |
| DEL-005 | Lotus Wok | DEL | Delhi | Chinese | INR 510 | Mid | 599 |
| CHE-002 | Nizami Dum House | CHE | Chennai | Biryani | INR 420 | Mid | 669 |
| HYD-003 | Szechuan Wok | HYD | Hyderabad | Chinese | INR 370 | Mid | 430 |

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

| cuisine_clean | Bengaluru | Chennai | Delhi | Hyderabad | Mumbai | Pune | Grand Total |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Biryani | 3,673 | 1,195 | 1,227 | 1,464 | 3,285 | 516 | 11,360 |
| Burgers | 2,298 | 341 | 828 | 357 | 868 | 1,169 | 5,861 |
| Chinese | 649 | 670 | 3,074 | 699 | 1,597 | 296 | 6,985 |
| Desserts | 2,813 | 617 | 0 | 354 | 1,515 | 886 | 6,185 |
| Healthy Food | 3,609 | 229 | 2,526 | 245 | 1,722 | 683 | 9,014 |
| North Indian | 2,660 | 2,117 | 1,211 | 1,753 | 2,578 | 1,550 | 11,869 |
| Pizza | 1,564 | 718 | 927 | 794 | 1,864 | 1,598 | 7,465 |
| South Indian | 1,819 | 1,433 | 2,792 | 2,628 | 1,085 | 0 | 9,757 |
| Grand Total | 19,085 | 7,320 | 12,585 | 8,294 | 14,514 | 6,698 | 68,496 |

An empty cell (`0`) in this pivot table means there are zero retained restaurant listings (and therefore zero recorded orders) for that cuisine in that city within the cleaned 132-row dataset (specifically, Desserts in Delhi and South Indian in Pune have no retained listings).

### B2. Pivot 2: Orders by Cuisine and Price Tier
- **Source range:** `Cleaned_Data!A159:H291` (header row included, identical to Pivot 1)
- **Placement on `Pivots` tab:** `Pivots!A13:E22` (Rows: `cuisine_clean`, Columns: `price_tier` in order `Budget`, `Mid`, `Premium`, Values: Sum of `orders_30d`, Totals on)

| cuisine_clean | Budget | Mid | Premium | Grand Total |
| --- | --- | --- | --- | --- |
| Biryani | 1,912 | 6,657 | 2,791 | 11,360 |
| Burgers | 4,369 | 1,492 | 0 | 5,861 |
| Chinese | 3,134 | 3,851 | 0 | 6,985 |
| Desserts | 2,053 | 2,804 | 1,328 | 6,185 |
| Healthy Food | 148 | 4,192 | 4,674 | 9,014 |
| North Indian | 2,741 | 7,076 | 2,052 | 11,869 |
| Pizza | 373 | 4,906 | 2,186 | 7,465 |
| South Indian | 5,639 | 3,366 | 752 | 9,757 |
| Grand Total | 20,369 | 34,344 | 13,783 | 68,496 |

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

| cuisine_clean | listings | total_orders | orders_per_listing | share_of_orders | Matches Pivot 1? |
| --- | --- | --- | --- | --- | --- |
| Biryani | 15 | 11,360 | 757.3 | 16.6% | Yes |
| Burgers | 13 | 5,861 | 450.8 | 8.6% | Yes |
| Chinese | 18 | 6,985 | 388.1 | 10.2% | Yes |
| Desserts | 9 | 6,185 | 687.2 | 9.0% | Yes |
| Healthy Food | 17 | 9,014 | 530.2 | 13.2% | Yes |
| North Indian | 28 | 11,869 | 423.9 | 17.3% | Yes |
| Pizza | 13 | 7,465 | 574.2 | 10.9% | Yes |
| South Indian | 19 | 9,757 | 513.5 | 14.2% | Yes |
| Total | 132 | 68,496 | 518.9 | 100.0% | Yes |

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
Total orders depend heavily on how many restaurants a cuisine has on the platform, whereas orders per listing measures average demand per restaurant. North Indian leads total orders because it has 28 listings despite ranking sixth in orders per listing (423.9), while Desserts ranks second in orders per listing (687.2) with only 9 listings. Neither metric alone captures extreme outliers or small sample sizes, so median demand, listing counts, and volatility must be checked.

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

| cuisine | listings | mean_orders | median_orders | stdev_pop | stdev_div_mean |
| --- | --- | --- | --- | --- | --- |
| Biryani | 15 | 757.3 | 700 | 219.6 | 0.29 |
| Burgers | 13 | 450.8 | 398 | 150.2 | 0.33 |
| Chinese | 18 | 388.1 | 336.5 | 132.7 | 0.34 |
| Desserts | 9 | 687.2 | 672 | 156.1 | 0.23 |
| Healthy Food | 17 | 530.2 | 683 | 366.1 | 0.69 |
| North Indian | 28 | 423.9 | 436 | 109.5 | 0.26 |
| Pizza | 13 | 574.2 | 568 | 141.0 | 0.25 |
| South Indian | 19 | 513.5 | 520 | 125.5 | 0.24 |

### C2. Decision Rule Results
Decision rule applied to the 132 retained rows: (1) demand score = median `orders_30d`; (2) eligible if `listings >= 10`; (3) stable if `stdev_div_mean <= 0.60` (otherwise volatile); (4) recommend top 3 eligible, stable cuisines ranked by median.

**Exact `IF` formulas used in `Stats` (shown for row 2):**
- **`eligible?` (`G2`):** `=IF(B2>=10,"Yes","No")`
- **`stable?` (`H2`):** `=IF(F2<=0.6,"Yes","No")`
- **`final_status` (`I2`):** `=IF(G2="No","Excluded: fewer than 10 listings",IF(H2="No","Watch-list: volatile",IF(COUNTIFS($G$2:$G$9,"Yes",$H$2:$H$9,"Yes",$D$2:$D$9,">"&D2)<3,"Recommended "&(COUNTIFS($G$2:$G$9,"Yes",$H$2:$H$9,"Yes",$D$2:$D$9,">"&D2)+1),"Eligible, not selected")))`

**Decision Rule Table (ranked by demand score / median):**

| cuisine | listings | median | stdev_div_mean | eligible? | stable? | final_status |
| --- | --- | --- | --- | --- | --- | --- |
| Biryani | 15 | 700 | 0.29 | Yes | Yes | Recommended 1 |
| Healthy Food | 17 | 683 | 0.69 | Yes | No | Watch-list: volatile |
| Desserts | 9 | 672 | 0.23 | No | Yes | Excluded: fewer than 10 listings |
| Pizza | 13 | 568 | 0.25 | Yes | Yes | Recommended 2 |
| South Indian | 19 | 520 | 0.24 | Yes | Yes | Recommended 3 |
| North Indian | 28 | 436 | 0.26 | Yes | Yes | Eligible, not selected |
| Burgers | 13 | 398 | 0.33 | Yes | Yes | Eligible, not selected |
| Chinese | 18 | 336.5 | 0.34 | Yes | Yes | Eligible, not selected |

### C3. Hypothesis Check
**Hypothesis:** *"In each of my three recommended cuisines, at least half of the listings reach 600 or more orders in 30 days."*

**Exact formulas used in `Stats` (shown for row 13, `Biryani`):**
- **`listings` (`B13`):** `=COUNTIFS(Cleaned_Data!$E$160:$E$291,A13)`
- **`listings_ge_600` (`C13`):** `=COUNTIFS(Cleaned_Data!$E$160:$E$291,A13,Cleaned_Data!$H$160:$H$291,">=600")`
- **`empirical_probability` (`D13`):** `=C13/B13`
- **`verdict` (`E13`):** `=IF(D13>=0.5,"Supported","Not supported")`

| recommended_cuisine | listings | listings_ge_600 | empirical_probability | verdict |
| --- | --- | --- | --- | --- |
| Biryani | 15 | 11 | 0.73 | Supported |
| Pizza | 13 | 4 | 0.31 | Not supported |
| South Indian | 19 | 4 | 0.21 | Not supported |

- **Overall verdict:** **Not supported** — while the hypothesis is supported for **Biryani** (`0.73`), it is **not supported for Pizza (`0.31`) or South Indian (`0.21`)**.

**Implication for the investment case:**  
Biryani (0.73 probability) shows broad, consistent high-volume demand across listings and merits strong primary investment. Pizza (0.31) and South Indian (0.21) earn solid mid-range medians but rarely cross 600 orders, so their expansion case should be pitched selectively around high-performing price tiers rather than aggressive across-the-board onboarding.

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

| cuisine_clean | total_orders |
| --- | --- |
| North Indian | 11,869 |
| Biryani | 11,360 |
| South Indian | 9,757 |
| Healthy Food | 9,014 |
| Pizza | 7,465 |
| Chinese | 6,985 |
| Desserts | 6,185 |
| Burgers | 5,861 |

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

| recommended_cuisine | Budget | Mid | Premium |
| --- | --- | --- | --- |
| Biryani | 1,912 | 6,657 | 2,791 |
| Pizza | 373 | 4,906 | 2,186 |
| South Indian | 5,639 | 3,366 | 752 |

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

**To:** Head of Category Team, Swiggy  
**From:** Junior Analyst, Category Team  
**Subject:** Tier-1 Cuisine & Price-Tier Catalog Investment Recommendations  
**Date:** 19 December 2026

**Recommendation**  
Across Swiggy's six Tier-1 cities, we recommend prioritizing catalog investment in three cuisines ranked by median 30-day orders per listing: (1) Biryani (median 700), (2) Pizza (median 568), and (3) South Indian (median 520) (C2).

**Evidence**  
These three cuisines drive 28,582 orders (41.7% of all 68,496 retained orders) across 47 of 132 listings (B3, D1). Biryani leads in median (700) and mean orders per listing (757.3), generating 11,360 orders from 15 listings (B3, C1). Pizza contributes 7,465 orders from 13 listings (574.2 per listing; 0.25 ratio) (B3, C1). South Indian delivers 9,757 orders from 19 listings (0.24 ratio) (B3, C1). In Bengaluru, our top city (19,085 orders), Biryani leads at 3,673 orders (B4).

**Price tier**  
For Biryani, Mid tier (INR 300 to INR 599) leads with 6,657 orders (B2); proposal: onboard Mid-tier Biryani kitchens in Delhi and Pune (B1). For Pizza, Mid tier (INR 300 to INR 599) leads with 4,906 orders (B2); proposal: add Mid-tier pizzerias in Chennai, Hyderabad, and Delhi (B1). For South Indian, Budget tier (below INR 300) leads with 5,639 orders (B2); proposal: expand Budget tiffin listings in Pune (0 orders) and Mumbai (B1).

**Why not the biggest cuisines**  
The top three cuisines by total orders are North Indian (11,869), Biryani (11,360), and South Indian (9,757) (B4). Our rule kept Biryani (Rank 1) and South Indian (Rank 3), replaced North Indian with Pizza (Rank 2), and moved North Indian to eligible, not selected (C2). North Indian's volume reflects 28 listings rather than per-restaurant demand, with a median of 436 (C1); total orders alone rewards supply count.

**Watch-list and exclusions**  
Two high-median cuisines were removed by the rule: Healthy Food (median 683, 17 listings) moved to Watch-list: volatile in Step 4 because its 0.69 standard deviation-to-mean ratio exceeds 0.60 (C1, C2); Desserts (median 672, 0.23 ratio) was excluded in Step 3 for having 9 listings, below the 10-listing minimum (C1, C2).

**Risks**  
The C3 hypothesis (at least half of listings reach 600 orders) is supported for Biryani (0.73; 11 of 15) but not supported for Pizza (0.31; 4 of 13) or South Indian (0.21; 4 of 19), giving an overall verdict of not supported (C3). Data limits include small samples (13 to 19 listings), 18 dropped rows (9 duplicates, 6 blank orders, 3 errors above 3,000) (A5), and no margin data.

**Next step**  
Proposal: onboard 6 new listings over 30 days (2 Mid-tier Biryani, 2 Mid-tier Pizza, 2 Budget South Indian), with a proposed threshold of at least 4 reaching 500 orders in their first 30 days.

