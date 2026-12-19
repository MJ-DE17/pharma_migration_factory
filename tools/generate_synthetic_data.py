#!/usr/bin/env python3
"""
Synthetic data generator for DE-058 (Pharma migration factory).
TWO SOURCES, MULTIPLE INGESTION BATCHES:
  1. ERP (CSV)            -> products   (batches B001-B005)
  2. Distributor (JSONL)  -> sales_events (batches B001-B005, plus B006 = re-delivery of B002)
All data is synthetic. Seeded, so every run produces identical files.
Usage:  python tools/generate_synthetic_data.py --out data
        (in Databricks you can pass --out /Volumes/<catalog>/<schema>/raw_data)
"""
import argparse, hashlib, json, pathlib, shutil
from datetime import datetime, timedelta
import numpy as np, pandas as pd

ap = argparse.ArgumentParser()
ap.add_argument("--out", default="data")
ap.add_argument("--seed", type=int, default=58)
args = ap.parse_args()
OUT = pathlib.Path(args.out)
for sub in ("landing", "control", "answer_key"):
    if (OUT / sub).exists():
        shutil.rmtree(OUT / sub)
    (OUT / sub).mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(args.seed)

BASE = datetime(2026, 12, 1)                      # extract date of batch B001
def extract_date(k): return BASE + timedelta(days=k - 1)
def iso(d): return d.strftime("%Y-%m-%dT%H:%M:%S")
def pick(seq): return seq[int(rng.integers(len(seq)))]
def rand_minutes(lo, hi): return timedelta(minutes=int(rng.integers(lo, hi)))

faults = []            # answer key rows
manifest = []          # file manifest rows
def add_fault(fid, dataset, batch, desc, etype, rows_affected):
    faults.append(dict(fault_id=fid, dataset=dataset, batch_id=batch, description=desc,
                       expected_exception_type=etype, affected_rows=rows_affected))

# ---------------------------------------------------------------- SOURCE 1: ERP products (CSV)
NAMES = ["Paracetamol", "Amoxicillin", "Metformin", "Atorvastatin", "Omeprazole", "Cetirizine",
         "Azithromycin", "Ibuprofen", "Losartan", "Amlodipine", "Pantoprazole", "Ciprofloxacin",
         "Insulin Glargine", "Salbutamol", "Diclofenac", "Levothyroxine", "Clopidogrel", "Montelukast"]
STRENGTHS = ["5 mg", "10 mg", "20 mg", "40 mg", "100 mg", "250 mg", "500 mg", "650 mg", "1 g"]
FORMS = ["Tablet", "Capsule", "Injection", "Syrup", "Ointment", "Inhaler"]
prod_state, next_pid = {}, [1]

def make_product(last_modified):
    pid = f"P{next_pid[0]:04d}"; next_pid[0] += 1
    mfg = datetime(2025, 1, 1) + timedelta(days=int(rng.integers(0, 545)))
    exp = mfg + timedelta(days=int(rng.integers(730, 1096)))
    form = pick(FORMS)
    row = dict(product_id=pid, product_name=f"{pick(NAMES)} {pick(STRENGTHS)} {form}", dosage_form=form,
               lot_no=f"LOT-{mfg.year}-{int(pid[1:]):04d}", mfg_date=mfg.strftime("%Y-%m-%d"),
               expiry_date=exp.strftime("%Y-%m-%d"), unit_price=round(float(rng.uniform(2, 400)), 2),
               status="ACTIVE", last_modified=iso(last_modified))
    prod_state[pid] = row
    return dict(row)

def change_prices(k, n):
    changed = []
    for pid in rng.choice(sorted(prod_state), size=n, replace=False):
        r = prod_state[str(pid)]
        r["unit_price"] = round(r["unit_price"] * float(rng.uniform(0.95, 1.12)), 2)
        r["last_modified"] = iso(extract_date(k) + timedelta(hours=2) + rand_minutes(0, 120))
        changed.append(dict(r))
    return changed

def write_products(k, rows, name=None):
    rows = [rows[i] for i in rng.permutation(len(rows))]
    d = OUT / "landing/erp/products" / f"B{k:03d}"; d.mkdir(parents=True, exist_ok=True)
    f = d / (name or f"products_B{k:03d}.csv")
    pd.DataFrame(rows).to_csv(f, index=False)
    return f, rows

control_rows, products_files, snapshots = [], {}, {}
def snap(k): snapshots[k] = {pid: dict(r) for pid, r in prod_state.items()}
# B001: full initial load
rows = [make_product(datetime(2026, 10, 1) + rand_minutes(0, 60 * 24 * 60)) for _ in range(120)]
products_files[1] = write_products(1, rows); snap(1)

# B002: price changes + new products + F4 (null name) + F9 (exact duplicate rows)
rows = change_prices(2, 25) + [make_product(extract_date(2) + timedelta(hours=2) + rand_minutes(0, 120)) for _ in range(10)]
bad = []
for _ in range(2):
    r = make_product(extract_date(2) + timedelta(hours=3)); r["product_name"] = None
    prod_state.pop(r["product_id"]); bad.append(r)
dups = [dict(rows[0]), dict(rows[1])]
add_fault("F4", "products", "B002", "product_name missing (completeness)", "SOURCE_DATA", len(bad))
add_fault("F9", "products", "B002", "exact duplicate rows inside the file", "SOURCE_DATA", len(dups))
products_files[2] = write_products(2, rows + bad + dups); snap(2)

# B003: F4 expiry before manufacture, F8 control total row count mismatch
rows = change_prices(3, 15) + [make_product(extract_date(3) + timedelta(hours=2) + rand_minutes(0, 120)) for _ in range(8)]
bad = []
for _ in range(5):
    r = make_product(extract_date(3) + timedelta(hours=3))
    r["expiry_date"] = (datetime.strptime(r["mfg_date"], "%Y-%m-%d") - timedelta(days=int(rng.integers(10, 200)))).strftime("%Y-%m-%d")
    prod_state.pop(r["product_id"]); bad.append(r)
add_fault("F4", "products", "B003", "expiry_date earlier than mfg_date", "SOURCE_DATA", len(bad))
b003_changed = [r for r in rows if r["last_modified"].startswith(extract_date(3).strftime("%Y-%m-%d")) and r["product_id"] in prod_state]
products_files[3] = write_products(3, rows + bad); snap(3)

# B004: F4 bad prices, F3 stale out-of-order row
rows = change_prices(4, 12) + [make_product(extract_date(4) + timedelta(hours=2) + rand_minutes(0, 120)) for _ in range(6)]
badp = []
for pid, val in zip(rng.choice(sorted(prod_state), size=3, replace=False), [-5.0, 0.0, None]):
    r = dict(prod_state[str(pid)]); r["unit_price"] = val; r["last_modified"] = iso(extract_date(4) + timedelta(hours=4)); badp.append(r)
used = {r["product_id"] for r in rows} | {r["product_id"] for r in badp}
stale_src = pick([r for r in b003_changed if r["product_id"] in prod_state and r["product_id"] not in used])
stale = dict(stale_src); stale["unit_price"] = round(stale["unit_price"] * 0.9, 2); stale["last_modified"] = iso(extract_date(2) + timedelta(hours=1))
add_fault("F4", "products", "B004", "unit_price negative, zero or null", "SOURCE_DATA", len(badp))
add_fault("F3", "products", "B004", "stale out-of-order row (older last_modified than silver)", "SOURCE_DATA", 1)
products_files[4] = write_products(4, rows + badp + [stale]); snap(4)

# B005: clean incremental
rows = change_prices(5, 10) + [make_product(extract_date(5) + timedelta(hours=2) + rand_minutes(0, 120)) for _ in range(4)]
products_files[5] = write_products(5, rows); snap(5)

# control totals for products
for k, (f, rows_) in products_files.items():
    price_total = round(sum(r["unit_price"] for r in rows_ if r["unit_price"] is not None), 2)
    rc = len(rows_)
    if k == 3:
        rc += 2
        add_fault("F8", "products", "B003", "legacy control total says 2 more rows than delivered", "SOURCE_DATA", 2)
    control_rows.append(dict(dataset="products", batch_id=f"B{k:03d}", row_count=rc, amount_total=price_total))
    manifest.append(dict(source="erp", dataset="products", batch_id=f"B{k:03d}", file=str(f.relative_to(OUT)),
                         rows=len(rows_), sha256=hashlib.sha256(f.read_bytes()).hexdigest()))

# ---------------------------------------------------------------- SOURCE 2: Distributor sales_events (JSONL)
STATES = ["TN", "KA", "MH", "DL", "WB", "GJ", "KL", "UP"]
REGIONS = ["South", "North", "East", "West", "Central"]
customers = [dict(customer_id=f"C{i:04d}", customer_type=str(rng.choice(["Hospital", "Pharmacy", "Distributor"], p=[.3, .55, .15])),
                  license_no=f"DL-{pick(STATES)}-{int(rng.integers(100000, 999999))}", region=pick(REGIONS)) for i in range(1, 151)]
CHANNELS = ["DIRECT", "WHOLESALER", "ONLINE"]


def make_events(batch, n, w0, w1, with_channel, snap_k, prefix="E"):
    master = snapshots[snap_k]; pool, rows = sorted(master), []
    secs = int((w1 - w0).total_seconds())
    for i in range(n):
        pid = pool[int(rng.integers(len(pool)))]; prod = master[pid]; c = pick(customers)
        qty = int(rng.integers(1, 201)); ts = w0 + timedelta(seconds=int(rng.integers(0, secs)))
        r = dict(event_id=f"{prefix}-{batch}-{i + 1:05d}", distributor_id=f"D{int(rng.integers(1, 7)):02d}",
                 customer_id=c["customer_id"], customer_type=c["customer_type"], license_no=c["license_no"], region=c["region"],
                 product_id=pid, lot_no=prod["lot_no"], quantity=qty, unit_price=prod["unit_price"],
                 amount=round(qty * prod["unit_price"], 2), event_ts=iso(ts),
                 updated_at=iso(ts + rand_minutes(1, 30)))
        if with_channel: r["channel"] = pick(CHANNELS)
        rows.append(r)
    return rows

def window(k): return extract_date(k) - timedelta(days=1), extract_date(k)

def write_sales(k, rows, name=None):
    rows = [rows[i] for i in rng.permutation(len(rows))]
    d = OUT / "landing/distributor/sales_events" / f"B{k:03d}"; d.mkdir(parents=True, exist_ok=True)
    f = d / (name or f"sales_events_B{k:03d}.jsonl")
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    return f, rows

def idx(n, size, taken):
    free = [i for i in range(n) if i not in taken]
    chosen = [int(x) for x in rng.choice(free, size=size, replace=False)]
    taken.update(chosen); return chosen

sales_files, clean_ids = {}, {}
# B001: clean
rows = make_events("B001", 600, *window(1), False, 1); sales_files[1] = write_sales(1, rows)
# B002: clean (F7 transient failure is injected at run time via control/fault_injection.csv)
rows = make_events("B002", 700, *window(2), False, 2); sales_files[2] = write_sales(2, rows)
b002_rows = rows
# B003: F2 new column `channel`, F4 negative qty / bad timestamp, F5 orphan products
rows = make_events("B003", 800, *window(3), True, 3)
taken = set()
for i in idx(800, 12, taken):
    rows[i]["quantity"] = -abs(rows[i]["quantity"]); rows[i]["amount"] = round(rows[i]["quantity"] * rows[i]["unit_price"], 2)
for i in idx(800, 8, taken): rows[i]["event_ts"] = "31/13/2026 25:61"
for n, i in enumerate(idx(800, 15, taken)): rows[i]["product_id"] = f"P{9001 + n}"
b003_clean = [r for j, r in enumerate(rows) if j not in taken]
add_fault("F2", "sales_events", "B003", "new column `channel` appears (schema evolution), present in all 800 rows", "SOURCE_DATA", 800)
add_fault("F4", "sales_events", "B003", "negative quantity", "SOURCE_DATA", 12)
add_fault("F4", "sales_events", "B003", "unparseable event_ts", "SOURCE_DATA", 8)
add_fault("F5", "sales_events", "B003", "product_id not in product master (orphan)", "DOWNSTREAM_DEPENDENCY", 15)
sales_files[3] = write_sales(3, rows)
# B004: F3 late arrivals + duplicates, F4 bad license / amount mismatch, F6 delayed delivery
rows = make_events("B004", 710, *window(4), True, 4)
late = make_events("B004", 40, *window(2), True, 4, prefix="EL")
taken = set()
for i in idx(710, 10, taken): rows[i]["license_no"] = pick(["LIC123", "DL-TN-12AB56", "", "dl-ka-123456", "DL-XX-99"])
for i in idx(710, 6, taken): rows[i]["amount"] = round(rows[i]["amount"] * 1.25 + 5, 2)
dup_rows = [dict(r) for r in rows[:12]]
all_rows = rows + late + dup_rows
add_fault("F3", "sales_events", "B004", "late-arriving events whose event_ts belongs to the B002 window", "SOURCE_DATA", 40)
add_fault("F9", "sales_events", "B004", "exact duplicate event rows inside the file", "SOURCE_DATA", 12)
add_fault("F4", "sales_events", "B004", "malformed license_no", "SOURCE_DATA", 10)
add_fault("F4", "sales_events", "B004", "amount does not equal quantity x unit_price", "SOURCE_DATA", 6)
add_fault("F6", "sales_events", "B004", "file delivered about 26 hours after expected time (freshness breach)", "DOWNSTREAM_DEPENDENCY", len(all_rows))
sales_files[4] = write_sales(4, all_rows)
# B005: orphans, legitimate corrections, stale out-of-order updates, F8 amount control mismatch
rows = make_events("B005", 650, *window(5), True, 5)
taken = set()
for n, i in enumerate(idx(650, 10, taken)): rows[i]["product_id"] = f"P{9101 + n}"
corr, stale_ev = [], []
for r in b003_clean[:10]:
    c = dict(r); c["quantity"] = c["quantity"] + 5; c["amount"] = round(c["quantity"] * c["unit_price"], 2)
    c["updated_at"] = iso(extract_date(5) + timedelta(hours=1) + rand_minutes(0, 60)); corr.append(c)
for r in b003_clean[10:15]:
    s = dict(r); s["quantity"] = s["quantity"] + 9; s["amount"] = round(s["quantity"] * s["unit_price"], 2)
    s["updated_at"] = iso(datetime.strptime(r["updated_at"], "%Y-%m-%dT%H:%M:%S") - timedelta(hours=3)); stale_ev.append(s)
add_fault("F5", "sales_events", "B005", "product_id not in product master (orphan)", "DOWNSTREAM_DEPENDENCY", 10)
add_fault("F3", "sales_events", "B005", "10 legitimate corrections of B003 events (newer updated_at, must update)", "SOURCE_DATA", 10)
add_fault("F3", "sales_events", "B005", "5 stale updates of B003 events (older updated_at, must NOT overwrite)", "SOURCE_DATA", 5)
sales_files[5] = write_sales(5, rows + corr + stale_ev)
# B006: F1 exact re-delivery of B002 under a new file name
f2, _ = sales_files[2]
d6 = OUT / "landing/distributor/sales_events/B006"; d6.mkdir(parents=True, exist_ok=True)
f6 = d6 / "sales_events_B006_redelivery.jsonl"; f6.write_bytes(f2.read_bytes())
sales_files[6] = (f6, [json.loads(x) for x in f6.read_text().splitlines()])
add_fault("F1", "sales_events", "B006", "byte-identical re-delivery of B002 under a new file name", "SOURCE_DATA", len(sales_files[6][1]))
add_fault("F7", "sales_events", "B002", "simulated transient read error on first attempt (see control/fault_injection.csv)", "TRANSIENT_TECHNICAL", 0)

for k, (f, rows_) in sales_files.items():
    if k == 6: manifest.append(dict(source="distributor", dataset="sales_events", batch_id="B006", file=str(f.relative_to(OUT)),
                                    rows=len(rows_), sha256=hashlib.sha256(f.read_bytes()).hexdigest())); continue
    amt = round(sum(r["amount"] for r in rows_), 2)
    if k == 5:
        amt = round(amt + 18450.75, 2)
        add_fault("F8", "sales_events", "B005", "legacy control amount is 18450.75 higher than delivered", "SOURCE_DATA", 0)
    control_rows.append(dict(dataset="sales_events", batch_id=f"B{k:03d}", row_count=len(rows_), amount_total=amt))
    manifest.append(dict(source="distributor", dataset="sales_events", batch_id=f"B{k:03d}", file=str(f.relative_to(OUT)),
                         rows=len(rows_), sha256=hashlib.sha256(f.read_bytes()).hexdigest()))

# ---------------------------------------------------------------- control files
pd.DataFrame(control_rows).to_csv(OUT / "control/legacy_control_totals.csv", index=False)

sched = []
for ds in ("products", "sales_events"):
    for k in range(1, 7 if ds == "sales_events" else 6):
        exp = extract_date(k) + timedelta(hours=6)
        lag = int(rng.integers(5, 45)) if k != 6 else 12
        if ds == "sales_events" and k == 4: lag = 1560
        sched.append(dict(dataset=ds, batch_id=f"B{k:03d}", expected_arrival_ts=iso(exp),
                          actual_arrival_ts=iso(exp + timedelta(minutes=lag)), sla_lag_minutes=120))
pd.DataFrame(sched).to_csv(OUT / "control/delivery_schedule.csv", index=False)

pd.DataFrame([dict(fault_id="F7", dataset="sales_events", batch_id="B002", step="ingest", behaviour="raise_transient_error",
                   fail_attempts=1, message="Simulated transient storage read timeout")]).to_csv(OUT / "control/fault_injection.csv", index=False)

hist = []
def hist_rows(ds, mean_rows, sd_rows):
    bad_at = {7: "reject_spike", 16: "volume_drop", 24: "late_delivery"}
    for i in range(1, 31):
        r = dict(dataset=ds, batch_id=f"H{i:03d}", row_count=int(max(5, rng.normal(mean_rows, sd_rows))),
                 null_rate=round(abs(float(rng.normal(0.002, 0.001))), 4), reject_rate=round(abs(float(rng.normal(0.010, 0.004))), 4),
                 duplicate_rate=round(abs(float(rng.normal(0.003, 0.002))), 4), arrival_lag_min=int(max(0, rng.normal(20, 12))),
                 label_is_fault=0, label_fault_type="")
        t = bad_at.get(i)
        if t == "reject_spike": r.update(reject_rate=round(float(rng.uniform(0.12, 0.2)), 4), null_rate=round(float(rng.uniform(0.04, 0.07)), 4))
        if t == "volume_drop": r.update(row_count=int(r["row_count"] * 0.3))
        if t == "late_delivery": r.update(arrival_lag_min=int(rng.integers(1300, 1700)))
        if t: r.update(label_is_fault=1, label_fault_type=t)
        hist.append(r)
hist_rows("products", 35, 6); hist_rows("sales_events", 700, 70)
pd.DataFrame(hist).to_csv(OUT / "control/batch_history.csv", index=False)

pd.DataFrame([
 dict(dataset="products", source_system="erp", format="csv", business_key="product_id", change_ts_col="last_modified",
      landing_path="landing/erp/products", sla_lag_minutes=120, criticality_weight=1.0),
 dict(dataset="sales_events", source_system="distributor", format="json", business_key="event_id", change_ts_col="updated_at",
      landing_path="landing/distributor/sales_events", sla_lag_minutes=120, criticality_weight=1.5)]).to_csv(OUT / "control/ctl_dataset_config.csv", index=False)

R = lambda rid, ds, typ, desc, expr, sev, onfail, etype: dict(rule_id=rid, dataset=ds, rule_type=typ, description=desc,
        valid_expression=expr, severity=sev, on_fail=onfail, exception_type_on_fail=etype)
pd.DataFrame([
 R("PRD_001", "products", "completeness", "product_id present", "product_id IS NOT NULL AND trim(product_id) <> ''", "HIGH", "QUARANTINE", "SOURCE_DATA"),
 R("PRD_002", "products", "completeness", "product_name present", "product_name IS NOT NULL AND trim(product_name) <> ''", "MEDIUM", "QUARANTINE", "SOURCE_DATA"),
 R("PRD_003", "products", "validity", "unit_price positive", "unit_price IS NOT NULL AND unit_price > 0", "HIGH", "QUARANTINE", "SOURCE_DATA"),
 R("PRD_004", "products", "validity", "expiry after manufacture", "try_cast(expiry_date AS DATE) > try_cast(mfg_date AS DATE)", "HIGH", "QUARANTINE", "SOURCE_DATA"),
 R("PRD_005", "products", "uniqueness", "one row per product_id per batch (latest wins)", "rn = 1", "LOW", "SUPERSEDE", "SOURCE_DATA"),
 R("SAL_001", "sales_events", "completeness", "event_id present", "event_id IS NOT NULL", "HIGH", "QUARANTINE", "SOURCE_DATA"),
 R("SAL_002", "sales_events", "validity", "quantity positive", "quantity > 0", "HIGH", "QUARANTINE", "SOURCE_DATA"),
 R("SAL_003", "sales_events", "validity", "event_ts parseable", "try_cast(event_ts AS TIMESTAMP) IS NOT NULL", "HIGH", "QUARANTINE", "SOURCE_DATA"),
 R("SAL_004", "sales_events", "validity", "license_no pattern", "license_no RLIKE '^DL-[A-Z]{2}-[0-9]{6}$'", "MEDIUM", "QUARANTINE", "SOURCE_DATA"),
 R("SAL_005", "sales_events", "referential", "product_id exists in product master", "product_id IN (SELECT product_id FROM silver_products)", "HIGH", "QUARANTINE", "DOWNSTREAM_DEPENDENCY"),
 R("SAL_006", "sales_events", "validity", "amount equals quantity x unit_price (tolerance 0.05)", "abs(amount - quantity * unit_price) <= 0.05", "MEDIUM", "QUARANTINE", "SOURCE_DATA"),
 R("SAL_007", "sales_events", "uniqueness", "one row per event_id per batch (latest updated_at wins)", "rn = 1", "LOW", "SUPERSEDE", "SOURCE_DATA"),
 R("SCH_001", "sales_events", "schema", "no unexpected columns (new columns are logged and evolved after approval)", "schema_matches_expected", "MEDIUM", "WARN", "SOURCE_DATA"),
 R("FRS_001", "all", "freshness", "arrival lag within sla_lag_minutes", "arrival_lag_min <= sla_lag_minutes", "HIGH", "WARN", "DOWNSTREAM_DEPENDENCY"),
 R("REC_001", "all", "reconciliation", "delivered row count equals legacy control row_count", "source_rows = control_row_count", "HIGH", "WARN", "SOURCE_DATA"),
 R("REC_002", "all", "reconciliation", "amount total within 0.5 percent of legacy control", "abs(amount_total - control_amount) <= 0.005 * control_amount", "HIGH", "WARN", "SOURCE_DATA")
]).to_csv(OUT / "control/ctl_rule_catalog.csv", index=False)

pd.DataFrame(faults).to_csv(OUT / "answer_key/planted_faults.csv", index=False)
pd.DataFrame(manifest).to_csv(OUT / "answer_key/file_manifest.csv", index=False)

(OUT / "README_data.md").write_text("""# Synthetic data for DE-058
Two sources, several ingestion batches. All values are synthetic.
- `landing/erp/products/B001..B005/*.csv`  (ERP, CSV, incremental extracts; B001 is the full load)
- `landing/distributor/sales_events/B001..B006/*.jsonl` (distributor feed, JSON lines; B006 is a re-delivery of B002)
- `control/` : metadata the pipeline may read (control totals from the legacy system, delivery schedule, fault injection, batch history, rule and dataset config seeds)
- `answer_key/` : planted faults and file hashes. For VALIDATION ONLY. The pipeline must not read these to make decisions.
Upload `landing/` and `control/` to the volume `raw_data` (keep the folder structure).
""", encoding="utf-8")
print("done:", OUT.resolve())
