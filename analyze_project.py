import csv
import math
from collections import Counter, defaultdict
from pathlib import Path
import pandas as pd
import numpy as np

CSV_PATH = Path(__file__).resolve().parent / "raw_data.csv"

with open(CSV_PATH, "r", encoding="utf-8", newline="") as f:
    rows = list(csv.reader(f))

header = rows[0]
data = rows[1:]
print(f"Header ({len(header)} cols): {header}")
print(f"Data rows: {len(data)}")
assert len(header) == 7
assert len(data) == 150

# Check D1: Duplicate rows
seen_ids = set()
dup_indices = []
for idx, r in enumerate(data, start=2):
    rid = r[0]
    if rid in seen_ids:
        dup_indices.append((idx, rid))
    else:
        seen_ids.add(rid)
print(f"\nD1: Unique IDs = {len(seen_ids)}, Duplicate rows = {len(dup_indices)}")
print("Duplicate rows:", dup_indices)

# Check D2: Distinct cuisine labels (case-insensitive) and case-sensitive
raw_cuisines_exact = Counter(r[4] for r in data)
raw_cuisines_lower = Counter(r[4].strip().lower() for r in data)
print(f"\nD2: Distinct cuisine labels (exact): {len(raw_cuisines_exact)}")
print(f"D2: Distinct cuisine labels (case-insensitive): {len(raw_cuisines_lower)}")
for k, v in sorted(raw_cuisines_lower.items()):
    exact_variants = [ek for ek in raw_cuisines_exact if ek.strip().lower() == k]
    print(f"  {k!r:20s} count={v:3d}  variants={exact_variants}")

# Mapping
CUISINE_MAP = {
    "north indian": "North Indian",
    "north-indian": "North Indian",
    "nth indian": "North Indian",
    "n. indian": "North Indian",
    "south indian": "South Indian",
    "s. indian": "South Indian",
    "south-indian": "South Indian",
    "chinese": "Chinese",
    "chineese": "Chinese",
    "chinese food": "Chinese",
    "biryani": "Biryani",
    "biriyani": "Biryani",
    "briyani": "Biryani",
    "pizza": "Pizza",
    "piza": "Pizza",
    "pizzas": "Pizza",
    "burgers": "Burgers",
    "burger": "Burgers",
    "burgrs": "Burgers",
    "desserts": "Desserts",
    "deserts": "Desserts",
    "dessert": "Desserts",
    "healthy food": "Healthy Food",
    "health food": "Healthy Food",
    "healthy": "Healthy Food",
}
print(f"CUISINE_MAP entries: {len(CUISINE_MAP)}")
for k in raw_cuisines_lower:
    assert k in CUISINE_MAP, f"Missing mapping for {k}"

# Count rows where raw cuisine != standard cuisine name (exact vs case-insensitive)
d2_rows_not_exact = sum(1 for r in data if r[4] != CUISINE_MAP[r[4].strip().lower()])
d2_rows_not_ci = sum(1 for r in data if r[4].strip().lower() != CUISINE_MAP[r[4].strip().lower()].lower())
print(f"D2 rows where raw label != standard name (exact case): {d2_rows_not_exact}")
print(f"D2 rows where raw label != standard name (case-insensitive): {d2_rows_not_ci}")

# Check D3: Price stored as text ("INR ...")
d3_rows = [(idx, r[0], r[5]) for idx, r in enumerate(data, start=2) if r[5].startswith("INR")]
print(f"\nD3: Price starts with INR count = {len(d3_rows)}")
print("D3 rows:", d3_rows)

# Check D4: Missing city
d4_rows = [(idx, r[0], r[2], r[3]) for idx, r in enumerate(data, start=2) if r[3].strip() == ""]
print(f"\nD4: Blank city count = {len(d4_rows)}")
print("D4 rows:", d4_rows)

# Check D5: Missing orders_30d
d5_rows = [(idx, r[0], r[6]) for idx, r in enumerate(data, start=2) if r[6].strip() == ""]
print(f"\nD5: Blank orders_30d count = {len(d5_rows)}")
print("D5 rows:", d5_rows)

# Check D6: orders_30d > 3000
d6_rows = [(idx, r[0], r[6]) for idx, r in enumerate(data, start=2) if r[6].strip() != "" and int(r[6]) > 3000]
print(f"\nD6: orders_30d > 3000 count = {len(d6_rows)}")
print("D6 rows:", d6_rows)

# Verify non-overlap of D1, D5, D6
dup_set = {x[0] for x in dup_indices}
d5_set = {x[0] for x in d5_rows}
d6_set = {x[0] for x in d6_rows}
print("\nOverlap checks:", dup_set & d5_set, dup_set & d6_set, d5_set & d6_set)

CITY_MAP = {
    "BLR": "Bengaluru",
    "MUM": "Mumbai",
    "DEL": "Delhi",
    "HYD": "Hyderabad",
    "CHE": "Chennai",
    "PUN": "Pune",
}

def price_tier(p):
    if p < 300:
        return "Budget"
    elif p <= 599:
        return "Mid"
    else:
        return "Premium"

# Build cleaned rows
seen = set()
cleaned = []
for idx, r in enumerate(data, start=2):
    rid, rname, ccode, city, raw_cuis, raw_price, raw_orders = r
    is_dup = rid in seen
    seen.add(rid)
    cuis_clean = CUISINE_MAP[raw_cuis.strip().lower()]
    city_clean = CITY_MAP[ccode]
    p_inr = int(raw_price.replace("INR ", "").strip())
    tier = price_tier(p_inr)
    is_d5 = (raw_orders.strip() == "")
    is_d6 = (not is_d5 and int(raw_orders) > 3000)
    keep = (not is_dup) and (not is_d5) and (not is_d6)
    if keep:
        cleaned.append({
            "orig_row": idx,
            "restaurant_id": rid,
            "restaurant_name": rname,
            "city_code": ccode,
            "city_clean": city_clean,
            "cuisine_clean": cuis_clean,
            "price_inr": p_inr,
            "price_tier": tier,
            "orders_30d": int(raw_orders),
        })

df = pd.DataFrame(cleaned)
print(f"\nCleaned rows: {len(df)}")
print(f"Total orders_30d: {df['orders_30d'].sum()}")
print("\nRetained rows by price_tier:")
print(df['price_tier'].value_counts())
print("\nTotal orders by city_clean:")
print(df.groupby('city_clean')['orders_30d'].sum().sort_values(ascending=False))
print("\nRetained rows by city_clean:")
print(df['city_clean'].value_counts())

print("\nFirst 10 retained rows:")
print(df[['restaurant_id','restaurant_name','city_code','city_clean','cuisine_clean','price_inr','price_tier','orders_30d']].head(10).to_string(index=False))

# Part B: Pivots & Cuisine Summary
print("\n=== PART B ===")
p1 = pd.pivot_table(df, values='orders_30d', index='cuisine_clean', columns='city_clean', aggfunc='sum', fill_value=0, margins=True, margins_name='Grand Total')
print("\nPivot 1 (Cuisine x City):")
print(p1)

p2 = pd.pivot_table(df, values='orders_30d', index='cuisine_clean', columns='price_tier', aggfunc='sum', fill_value=0, margins=True, margins_name='Grand Total')
p2 = p2[['Budget', 'Mid', 'Premium', 'Grand Total']]
print("\nPivot 2 (Cuisine x Price Tier):")
print(p2)

total_all = df['orders_30d'].sum()
b3 = df.groupby('cuisine_clean').agg(
    listings=('orders_30d', 'count'),
    total_orders=('orders_30d', 'sum'),
).reset_index()
b3['orders_per_listing'] = (b3['total_orders'] / b3['listings']).round(1)
b3['share_pct'] = (b3['total_orders'] / total_all * 100).round(1)
print("\nB3 Cuisine Summary:")
print(b3.sort_values('total_orders', ascending=False).to_string(index=False))
print("Sum of shares:", b3['share_pct'].sum())

# Part C: Stats & Decision Rule
print("\n=== PART C ===")
c1_rows = []
for cuis, g in df.groupby('cuisine_clean'):
    vals = g['orders_30d'].to_numpy()
    n = len(vals)
    mean_v = float(np.mean(vals))
    med_v = float(np.median(vals))
    std_p = float(np.std(vals, ddof=0))
    std_s = float(np.std(vals, ddof=1))
    cv_p = std_p / mean_v
    cv_s = std_s / mean_v
    cnt_600 = int(np.sum(vals >= 600))
    prob_600 = cnt_600 / n
    c1_rows.append({
        'cuisine': cuis,
        'listings': n,
        'mean': mean_v,
        'median': med_v,
        'stdev_p': std_p,
        'cv_p': cv_p,
        'stdev_s': std_s,
        'cv_s': cv_s,
        'cnt_600': cnt_600,
        'prob_600': prob_600
    })

c1_df = pd.DataFrame(c1_rows).sort_values('median', ascending=False)
print("\nC1 & C2 Stats:")
print(c1_df.to_string(index=False))

# Part D: Slicer Tests
print("\n=== PART D SLICER TESTS ===")
t1 = df[df['city_clean'] == 'Bengaluru']
print("Test 1 (city=Bengaluru): Grand Total =", t1['orders_30d'].sum())
print(t1.groupby('cuisine_clean')['orders_30d'].sum().sort_values(ascending=False))

t2 = df[(df['city_clean'] == 'Mumbai') & (df['price_tier'] == 'Premium')]
print("\nTest 2 (city=Mumbai & tier=Premium): Grand Total =", t2['orders_30d'].sum())
print(t2.groupby('cuisine_clean')['orders_30d'].sum().sort_values(ascending=False))
