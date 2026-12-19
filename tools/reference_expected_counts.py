#!/usr/bin/env python3
"""
Independent pandas reference for DE-058. Computes the EXPECTED per-batch counts so the Databricks pipeline can be verified.
Semantics (the pipeline must match):
  1. Process in order: products B001..B005 and sales_events B001..B005 (products batch k BEFORE sales batch k). B006 is a duplicate delivery, skipped.
  2. Within a batch, rows with the same business key: keep the row with the latest change timestamp; the rest are SUPERSEDED (dup).
  3. Validate the kept rows with the rule catalog; the FIRST failing rule quarantines the row. SAL_005 checks silver_products as of that moment.
  4. MERGE valid rows into silver: insert if new key; update if change_ts is strictly newer; otherwise ignore as SUPERSEDED (stale).
  5. Invariant per batch: bronze = inserted + updated + quarantined + superseded(dup + stale).
Usage: python tools/reference_expected_counts.py --data data
"""
import argparse, glob, json, pathlib, re
import pandas as pd

ap = argparse.ArgumentParser(); ap.add_argument("--data", default="data"); a = ap.parse_args()
D = pathlib.Path(a.data)
P = {k: pd.read_csv(D / f"landing/erp/products/B00{k}/products_B00{k}.csv") for k in range(1, 6)}
S = {k: pd.DataFrame([json.loads(l) for l in open(glob.glob(str(D / f"landing/distributor/sales_events/B00{k}/*.jsonl"))[0])]) for k in range(1, 6)}
lic = re.compile(r"^DL-[A-Z]{2}-[0-9]{6}$")
silver_p, silver_s, rows, qrows = {}, {}, [], []

def dedup(df, key, ts):
    df = df.sort_values([key, ts], ascending=[True, False], kind="stable")
    keep = df.drop_duplicates(key, keep="first")
    return keep, len(df) - len(keep)

def merge(ok, key, ts, state):
    ins = upd = stale = 0
    for r in ok.itertuples():
        k, t = getattr(r, key), getattr(r, ts)
        if k not in state: state[k] = t; ins += 1
        elif t > state[k]: state[k] = t; upd += 1
        else: stale += 1
    return ins, upd, stale

def pfail(r):
    if pd.isna(r.product_id) or str(r.product_id).strip() == "": return "PRD_001"
    if pd.isna(r.product_name) or str(r.product_name).strip() == "": return "PRD_002"
    if pd.isna(r.unit_price) or r.unit_price <= 0: return "PRD_003"
    if not (pd.to_datetime(r.expiry_date, errors="coerce") > pd.to_datetime(r.mfg_date, errors="coerce")): return "PRD_004"

def sfail(r):
    if pd.isna(r.event_id): return "SAL_001"
    if r.quantity <= 0: return "SAL_002"
    if pd.isna(pd.to_datetime(r.event_ts, errors="coerce", format="%Y-%m-%dT%H:%M:%S")): return "SAL_003"
    if not lic.match(str(r.license_no)): return "SAL_004"
    if r.product_id not in silver_p: return "SAL_005"
    if abs(r.amount - r.quantity * r.unit_price) > 0.05: return "SAL_006"

for k in range(1, 6):
    for ds, df, key, ts, failf, state in (("products", P[k], "product_id", "last_modified", pfail, silver_p),
                                          ("sales_events", S[k], "event_id", "updated_at", sfail, silver_s)):
        n = len(df); keep, dup = dedup(df, key, ts)
        keep = keep.assign(fail=keep.apply(failf, axis=1))
        q, ok = keep[keep.fail.notna()], keep[keep.fail.isna()]
        ins, upd, stale = merge(ok, key, ts, state)
        rows.append(dict(dataset=ds, batch_id=f"B00{k}", bronze_rows=n, inserted=ins, updated=upd, quarantined=len(q),
                         superseded_dup=dup, superseded_stale=stale, balanced=n == ins + upd + len(q) + dup + stale))
        for rule, c in q.fail.value_counts().items(): qrows.append(dict(dataset=ds, batch_id=f"B00{k}", rule_id=rule, quarantined=int(c)))

exp = pd.DataFrame(rows); qr = pd.DataFrame(qrows)
(D / "answer_key").mkdir(exist_ok=True)
exp.to_csv(D / "answer_key/expected_counts.csv", index=False); qr.to_csv(D / "answer_key/expected_quarantine_by_rule.csv", index=False)
pd.set_option("display.width", 200)
print(exp.to_string(index=False)); print(); print(qr.to_string(index=False))
tot = exp.groupby("dataset")[["bronze_rows", "inserted", "updated", "quarantined", "superseded_dup", "superseded_stale"]].sum()
print("\nTOTALS\n", tot.to_string())
print(f"\nExpected silver_products = {len(silver_p)} | silver_sales_events = {len(silver_s)} | gold_dim_product = {len(silver_p)} | gold_fact_sales = {len(silver_s)}")
assert exp.balanced.all(), "invariant broken in reference"
