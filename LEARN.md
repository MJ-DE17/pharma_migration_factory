# LEARN.md — DE-058 Pharma Historical Data Migration Factory

> **Who this is for:** Anyone opening this project for the first time — judges, reviewers, engineers, or business stakeholders. You don't need prior knowledge of Databricks or this hackathon to understand what we built, why it matters, and how every piece fits together.

---

## 1. The One-Minute Story

A pharmaceutical company needs to move years of legacy data from **two separate systems** into one trusted Databricks lakehouse:
- **ERP System (`products`, CSV):** the master catalog of medicines (name, dosage, lot, manufacture/expiry date, price, status).
- **Distributor System (`sales_events`, JSON Lines):** historical sales orders (event ID, customer details embedded in the row, drug license, product sold, quantity, price, total amount, timestamps).

**The catch:** Real-world legacy migrations are messy. Files arrive twice under new names, rows contain typos or negative quantities, new columns suddenly appear mid-history, older stale updates try to overwrite newer corrections, deliveries arrive a day late, and legacy control totals don't always match. In a regulated **pharma** business, quietly dropping or corrupting even one row is unacceptable.

**What we built:** A **metadata-driven, zero-silent-loss Migration Factory** on Databricks Serverless.
- Every single input row is accounted for — either cleaned and promoted to **Gold**, **quarantined** with the exact failing rule and raw evidence, or counted as **superseded** (duplicate or stale).
- Rules and dataset configs live in **database tables** (`ctl_dataset_config`, `ctl_rule_catalog`), not hard-coded scripts.
- **SQL/Python compute every number** — an AI model (`system.ai.claude-sonnet-5-5`) only *explains* stored evidence JSON, and a deterministic **grounding check** catches if the AI ever rounds or invents a number.
- A live **AI/BI Dashboard** shows health and risk at a glance, and a **Streamlit Operations App** lets a human review evidence, inspect AI grounding, trace any record end-to-end, and approve/reject actions with full audit logging.

---

## 2. How the Data Flows (Big Picture)

```text
Legacy Files (UC Volume: manasadevi_j.pharma_migration.raw_data/data)
  ├── control/*.csv                     (configs, 16 DQ rules, legacy totals, schedule, 60 historical batches, fault switch)
  ├── landing/erp/products/B001..B005/  (CSV, 223 rows total)
  └── landing/distributor/sales_events/B001..B006/ (JSONL, 3,527 rows loaded; B006 skipped as duplicate)
                │
                ▼
  BRONZE (manasadevi_j.bronze)  — Append-only raw strings + audit columns + _rescued_data
                │                 Nothing is dropped or silently nulled.
                ▼
  SILVER (manasadevi_j.silver)  — Strict batch order: products B00k BEFORE sales_events B00k
    ├── In-batch dedupe          (latest timestamp wins; extras counted as superseded_dup)
    ├── Rule catalog validation  (first failing rule → quarantine_records with raw JSON payload)
    └── Latest-wins Delta MERGE  (insert new, update if strictly newer, ignore older as superseded_stale)
                │
                ▼
  GOLD (manasadevi_j.gold)      — Business-ready tables & views
    ├── gold_dim_product         (148 clean products)
    ├── gold_fact_sales          (3,439 clean sales events + product name/dosage + customer info + lineage)
    ├── gold_pipeline_health     (view: status, retries, 5-term balance)
    └── gold_business_impact     (view: revenue & units by region, channel, customer type)
                │
                ▼
  OPS & AI (manasadevi_j.pharma_migration)
    ├── recon_results            (proves zero silent loss on all 10 batches)
    ├── recon_control            (compares Bronze totals vs legacy reported totals)
    ├── anomaly_scores & eval    (robust z-scores + Precision/Recall/F1 on 60 historical batches)
    ├── exceptions               (19 deterministic F1–F9 incidents + grounded AI explanations)
    ├── action_audit             (human Approve / Reject decisions, non-destructive)
    └── validation_results       (proof table for Invariants I1–I5)
```

---

## 3. Why Batch Order Matters (`products` Before `sales_events`)

Rule **`SAL_005`** checks whether every sale references a real `product_id` inside `silver_products` **at that moment in history**.
So our pipeline always runs:
- `products B001` → `sales_events B001`
- `products B002` → `sales_events B002`
- `products B003` → `sales_events B003` (new column `channel` appears; 15 orphan sales caught!)
- `products B004` → `sales_events B004` (arrives 26 hours late; 1 stale product ignored!)
- `products B005` → `sales_events B005` (10 valid corrections updated, 5 stale ignored, 10 orphan sales caught!)
- `sales_events B006` → SHA-256 matches `B002` byte-for-byte → marked **`SKIPPED_DUPLICATE`**, **never loaded into Bronze**!

---

## 4. The Golden Conservation Formula (Zero Silent Loss)

For **every** dataset and batch, this equation must balance to the exact row:

```text
bronze_rows = inserted + updated + quarantined + superseded_dup + superseded_stale
```

| Dataset | Bronze Loaded | Inserted (Final Silver/Gold) | Updated (Corrections) | Quarantined | Superseded Dup | Superseded Stale | Balanced? |
|---|---:|---:|---:|---:|---:|---:|---|
| **`products`** | **223** | **148** | 62 | **10** | 2 | 1 | **100% (5/5 batches)** |
| **`sales_events`** | **3,527** | **3,439** | 10 | **61** | 12 | 5 | **100% (5/5 batches)** |

*Check it yourself:*
- Products: `148 + 62 + 10 + 2 + 1 = 223`
- Sales: `3,439 + 10 + 61 + 12 + 5 = 3,527`
- Every single number matches the independent reference script (`tools/reference_expected_counts.py` → `data/answer_key/expected_counts.csv`) **cell for cell**.

---

## 5. The 9 Real-World Faults We Caught (F1–F9)

| Fault | Plain-English Meaning | How the Factory Handled It |
|---|---|---|
| **F1** | Same file sent twice with a new name (`sales B006` = `B002`) | SHA-256 hash matched → skipped (`SKIPPED_DUPLICATE`), exception raised |
| **F2** | Unexpected new column `channel` starting in `sales B003` | Logged warning (`SCH_001`), saved in `_rescued_data` **and** nullable `channel` column |
| **F3** | Late events, valid corrections, and older stale updates | Delta `MERGE` updated 10 newer corrections and blocked 1 + 5 stale overwrites |
| **F4** | Bad values (missing name, expiry < mfg, price <= 0, qty <= 0, invalid timestamp `31/13/2026 25:61`, bad license, math mismatch) | Quarantined with exact `rule_id`, reason, and raw JSON payload |
| **F5** | Sales referencing unknown `product_id` (orphans) | Quarantined by `SAL_005` (`DOWNSTREAM_DEPENDENCY`): 15 in B003 + 10 in B005 |
| **F6** | File arrived **26 hours late** (1,560 min vs 120-min SLA) | Caught by `FRS_001` (`sales B004`, `$15.97M` delayed) |
| **F7** | Temporary storage read timeout | Retry loop failed attempt 1 (`WARN` logged), succeeded attempt 2 (`RESOLVED`) |
| **F8** | Legacy control totals disagree (`prod B003` `-2` rows; `sales B005` `-$18,450.75`) | Logged in `recon_control`; `prod B003` fails `REC_001`; `sales B005` (`0.1387%`, inside `0.5%` rule tolerance) still surfaced for variance review |
| **F9** | Exact duplicate rows inside one file | Kept 1 row (latest timestamp), counted 2 + 12 extras as `superseded_dup` |

---

## 6. How We Keep AI Honest (Responsible AI)

1. **Code decides; AI explains.** SQL and Python compute every count, dollar figure, z-score, risk score, priority, and exception type.
2. **Short evidence-only prompts.** `ai_query('system.ai.claude-sonnet-5-5', prompt)` receives only structured JSON evidence — never raw tables.
3. **Budget safety.** Results are cached by SHA-256 `evidence_hash` (re-runs spend `$0` extra) and capped (`<= 25` calls/run; we generated **6 summaries**, well under the `$40` budget).
4. **Deterministic numbers-grounding check (`I5`).** A regex validator checks that **every number** written by the AI appears verbatim inside the stored evidence JSON:
   - **5 summaries:** **`PASS`** (exact verbatim numbers).
   - **1 summary (`EXC-F6-sales_events-B004`):** **`FAIL` (UNVERIFIED)** — our validator *actually caught* the LLM abbreviating `15972777.93` as `$15.97M`, so the UI warns the user in red!
5. **No auto-execution.** Approvals only write audit records to `action_audit`; the Streamlit app's service principal is **read-only** on all 4 schemas and has **`MODIFY` only on `action_audit`**.

---

## 7. Anomaly Scoring in Plain English

- For every batch, we measure 5 signals: `row_count`, `null_rate`, `reject_rate`, `duplicate_rate`, and `arrival_lag_min`.
- We compare each signal to 30 historical batches using the **robust z-score**: `(value - median) / (1.4826 * MAD)` — resistant to outliers.
- **Key lesson learned:** Initially we used two-sided `abs(z)` for everything, which falsely flagged ultra-clean batches (`0` rejects vs ~1% normal → `z = -2.76`!). Switching to **one-sided `max(0, z)`** for error/lag rates (while keeping `abs(z)` for `row_count`) fixed it immediately:
  - Clean batches dropped below `20`: `sales B002 = 0.47`, `sales B001 = 8.77`, `sales B005 = 10.76`, `products B005 = 16.56`.
  - Faulted batches stood out sharply: `products B002–B004 = 100.0`, `sales B004 = 100.0`, `sales B003 = 49.55`.
- **Evaluated on 60 labelled historical batches (`scoring_eval`):** Threshold **`20.0`** achieved **TP=6, FP=0, FN=0, TN=54 → Precision 1.00, Recall 1.00, F1 1.00** (independently cross-checked in pure Python!).

---

## 8. The 10 Notebooks (In Order) & Shared Library

All notebooks live in `src/`, run serverless via `resources/jobs.yml`, and use **fully qualified three-part names** (`T(layer, table)`) — never `USE SCHEMA`.

- `src/factory_lib.py` — shared helpers (`read_factory_params`, `make_table_resolver`, `get_run_id`, `sha256_file`, `sql_literal`, `log_run`, `upsert_exception`).
- `00_setup.ipynb` — creates the 4 schemas, volume, and all Delta tables (`IF NOT EXISTS`).
- `01_load_data.ipynb` — verifies landed files exist (never regenerates data) & seeds control tables.
- `02_profile.ipynb` — profiles files & logs `channel` schema drift (`SCH_001` / F2).
- `03_bronze_ingest.ipynb` — SHA-256 manifest, skips `B006` (F1), retry loop (F7), appends raw strings + `_rescued_data`.
- `04_silver_merge.ipynb` — dedupe (F9), config-driven DQ rules & quarantine (F4/F5), latest-wins Delta `MERGE` (F3), writes `recon_results` & `dq_results`.
- `05_gold_build.ipynb` — builds `gold_dim_product`, `gold_fact_sales`, `gold_pipeline_health`, `gold_business_impact`, logs `fact_hash`.
- `06_dq_reconcile.ipynb` — builds `recon_control` (F8), checks freshness (F6) & drift (F2), creates deterministic `exceptions` (F1–F9).
- `07_exceptions_scoring.ipynb` — one-sided robust z-score, P/R/F1 `scoring_eval`, `priority`, queues `PENDING` rows in `action_audit`.
- `08_ai_incident.ipynb` — calls `ai_query('system.ai.claude-sonnet-5-5')` (cached, capped), runs regex grounding check (`I5`).
- `09_validation_trace.ipynb` — checks and records Invariants **I1–I5** in `validation_results` and traces `E-B001-00001` Bronze → Silver → Gold.

---

## 9. Important Gotchas We Hit & Solved (Key Learnings)

1. **Legacy `dbfs:/Volumes/...` API is disabled** for non-admins → use the Unity Catalog Files API (`/api/2.0/fs/...`) from CLI and `/Volumes/...` POSIX paths inside notebooks.
2. **Databricks Apps + Streamlit port:** Passing `--server.port=8501` in `app.yaml` broke the reverse proxy (`App Not Available`). Leaving `command: ["streamlit", "run", "app.py"]` lets Databricks auto-inject `STREAMLIT_SERVER_PORT`.
3. **AI/BI Dashboard `.lvdash.json` schema:** Early versions showed `Invalid widget definition`. Inspecting a working workspace dashboard (`databricks lakeview get`) revealed the exact required formats: `text` v1 (`encodings.text.lines`), `counter` v2 (`MAX(...)`, `data.queryName`), `table` v2 (`encodings.columns`), and `bar` v3 (`mark.layout: "group"`).
4. **Reconciliation tolerance nuance (`REC_002` / F8):** `sales_events/B005` differs from legacy control by `-$18,450.75` (`0.1387%`), technically *inside* the `0.5%` rule tolerance. We kept `within_tolerance` strictly true to `REC_002` **and** still raised an `F8` variance review exception whenever `abs(amount_diff) > $0.05`.
5. **CLI Profile vs Bundle Target:** OAuth CLI profile is `hackathonn` (double `n`) while bundle target stays `hackathon`. Wrapped cleanly in `.\dev.ps1` with zero `.env` or PAT dependencies.
6. **Databricks MCP workspace check:** Our local MCP server was pointing at a different workspace (`current_catalog() = workspace`). We flagged that honestly and cross-verified `scoring_eval` independently in local Python + CLI SQL (`-p hackathonn`).

---

## 10. How to Reproduce From Scratch (PowerShell)

```powershell
# 1. OAuth login (no PAT needed)
databricks auth login --host https://diggibyte.databricks.com --profile hackathonn
databricks current-user me -p hackathonn

# 2. Validate, deploy (Job + Dashboard + App), and run
.\dev.ps1 validate
.\dev.ps1 deploy
.\dev.ps1 run

# 3. Re-run to prove idempotency (I2: identical counts & Gold hash)
.\dev.ps1 run
```

**Live artifacts from our verified run (`439912314243312`):**
- **App:** `https://pharma-migration-ops-7474644116043573.aws.databricksapps.com`
- **Dashboard:** `[dev manasadevi_j] DE-058 Pharma Migration Factory` (ID: `01f1fb7953771c808a852cc359683994`)
- **Job Run:** `https://dbc-a1adf718-02a7.cloud.databricks.com/?o=7474644116043573#job/1012457540720203/run/439912314243312`

## Where to Go Next
- **Visual diagrams:** [docs/architecture.md](docs/architecture.md)
- **Full table & widget deep dive:** [docs/DE-058_Complete_Walkthrough.md](docs/DE-058_Complete_Walkthrough.md)
- **Timestamped proof log:** [docs/test_evidence.md](docs/test_evidence.md)
- **5-minute demo script:** [submission/demo_script.md](submission/demo_script.md)
- **Slide outline:** [submission/deck_outline.md](submission/deck_outline.md)
- **Assumptions & formulas:** [docs/assumptions.md](docs/assumptions.md)
