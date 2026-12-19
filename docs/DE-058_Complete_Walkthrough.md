# DE-058 Complete Walkthrough — Pharma Historical Data Migration Factory

> Purpose: Give you complete, crystal-clear understanding of everything built — from the business problem to every table, notebook, function, invariant, dashboard widget, and app button — ready for your demo, presentation, and reviewer Q&A.

---

## 1. The Problem & Business Goal

A **pharmaceutical company** is migrating historical data from **two legacy source systems** into a modern Databricks Lakehouse:
1. **ERP system** → product master catalog (`products`, CSV extracts)
2. **Distributor system** → historical sales transactions (`sales_events`, JSONL feeds)

**Why a simple copy fails in pharma (regulated industry):**
- **Duplicate deliveries** (same file sent twice under a new name) double-count revenue.
- **Duplicate rows inside a file** corrupt counts and KPIs.
- **Schema drift** (new column `channel` suddenly arrives mid-history) breaks rigid pipelines.
- **Malformed data** (negative quantity, unparseable timestamps like `31/13/2026 25:61`, expiry before manufacture date, null/negative prices, bad drug-license pattern) violates compliance.
- **Referential orphans** (`sales_events` referencing a `product_id` missing from product master).
- **Late & out-of-order updates** (older stale rows risk overwriting newer valid corrections).
- **SLA breaches** (files arriving 26 hours late).
- **Control-total mismatches** (legacy totals disagree with delivered files).
- **Transient storage errors** (temporary read timeout that should recover via retry, not page engineers).

**Our solution ("Migration Factory"):**
Instead of hard-coding fragile ETL scripts, we built a **metadata-driven, zero-silent-loss, auditable factory** where rules and datasets live in control tables (`ctl_dataset_config`, `ctl_rule_catalog`). Every single input row is accounted for — either promoted to **Silver/Gold**, **quarantined** with the exact failing rule & raw payload, or counted as **superseded** (duplicate or stale). An **AI/BI Dashboard** monitors health, and a **Streamlit Operations App** lets humans inspect anomalies, verify grounded AI explanations, and approve/reject actions safely with full audit logging.

---

## 2. Tech Stack

| Layer | Technology Used | Why |
|---|---|---|
| **Storage & Governance** | Unity Catalog (`manasadevi_j`), 4 schemas + Managed Volume (`raw_data`) | Strict catalog isolation, fine-grained grants, lineage |
| **Table Format** | Delta Lake | ACID `MERGE`, append-only Bronze, idempotent updates |
| **Compute & Orchestration** | Databricks Serverless **Lakeflow Jobs** | Zero cluster management; task retries & `repair-run` |
| **Packaging / IaC** | **Declarative Automation Bundles** (`databricks.yml`, `resources/*.yml`) | Single-command reproducible `validate` / `deploy` / `run` |
| **Authentication** | OAuth U2M (CLI `-p hackathonn`) & OAuth M2M (App Service Principal) | **Zero PAT tokens**, zero secrets stored in repo |
| **Languages** | Python (PySpark + stdlib) & Databricks SQL (`spark.sql(f"...")`) | Config-driven rules, deterministic SQL math |
| **AI Model** | `system.ai.claude-sonnet-5-5` via `ai_query(...)` | Explains stored evidence JSON only (never invents numbers) |
| **BI Reporting** | Databricks **AI/BI Dashboard** (`.lvdash.json`, published) | 2 pages, 15 native widgets on serverless SQL warehouse |
| **Operations UI** | **Databricks App** (Streamlit + Altair + `databricks-sql-connector`) | Interactive review, trace, and human approval workflow |

**Hard workspace facts:**
- Workspace: `https://diggibyte.databricks.com`
- Catalog: `manasadevi_j`
- SQL Warehouse: `manasadevi_j` (ID `af4e40081cabf387`, serverless 2X-Small)
- Volume root: `/Volumes/manasadevi_j/pharma_migration/raw_data/data`
- CLI profile: `hackathonn` | Bundle target: `hackathon`
- AI budget cap: `$40` total (we used only **6 cached calls** — pennies!)
- Access deadline: **3:30 PM IST, 19 Dec 2026** (export zip before **3:15 PM IST**)

---

## 3. Datasets & Schemas (Input Data)

Both sources live in `data/landing/` (mirrored in the UC volume `raw_data/data/landing/`).
`data/control/` holds **metadata** the pipeline is allowed to read.
`data/answer_key/` is **validation-only** — the pipeline never reads it to make decisions.

### Source 1: ERP Products (CSV)
- **Path:** `landing/erp/products/B001..B005/products_B00N.csv`
- **Batches:** `B001` = initial full load (120 rows); `B002`–`B005` = incremental extracts (39, 28, 22, 14 rows → **223 total**)
- **Business Key:** `product_id` | **Change Timestamp:** `last_modified`
- **Columns:**
  `product_id`, `product_name`, `dosage_form`, `lot_no`, `mfg_date`, `expiry_date`, `unit_price`, `status`, `last_modified`

### Source 2: Distributor Sales Events (JSON Lines)
- **Path:** `landing/distributor/sales_events/B001..B006/*.jsonl`
- **Batches:** `B001` (600), `B002` (700), `B003` (800), `B004` (762), `B005` (665) → **3,527 loaded**
  - `B006` (`sales_events_B006_redelivery.jsonl`, 700 rows) is a **byte-identical re-delivery of `B002`** → detected by SHA-256 hash, **skipped**, never loaded into Bronze (**F1**).
- **Business Key:** `event_id` | **Change Timestamp:** `updated_at`
- **Columns:**
  `event_id`, `distributor_id`, `customer_id`, `customer_type` (`Pharmacy`, `Hospital`, `Distributor`), `license_no` (pattern `^DL-[A-Z]{2}-[0-9]{6}$`), `region`, `product_id`, `lot_no`, `quantity`, `unit_price`, `amount`, `event_ts`, `updated_at`, **+ `channel` (`DIRECT`/`WHOLESALER`/`ONLINE`) starting in `B003` (F2 schema evolution)**.
- *Note:* Customer attributes (`customer_id`, `customer_type`, `license_no`, `region`) are embedded inside each sales event — there is no separate customer file.

### Control Files (`data/control/`)
| File | Purpose |
|---|---|
| `ctl_dataset_config.csv` | Declares each dataset's source system, format, business key, change column, landing path, SLA minutes (`120`), and criticality weight (`products=1.0`, `sales_events=1.5`) |
| `ctl_rule_catalog.csv` | **16 SQL data-quality rules** (`PRD_001..005`, `SAL_001..007`, `SCH_001`, `FRS_001`, `REC_001..002`) with SQL expression, severity, `on_fail`, and `exception_type_on_fail` |
| `legacy_control_totals.csv` | Row count & total amount reported by the legacy systems per batch (used to catch **F8**) |
| `delivery_schedule.csv` | Expected vs actual arrival timestamps per batch (used to catch **F6** 26-hour lag on `sales_events/B004`) |
| `fault_injection.csv` | Config triggering simulated transient read failure **F7** on `sales_events/B002` attempt 1 |
| `batch_history.csv` | **60 labelled historical batches** (30 `products`, 30 `sales_events`, with 6 labelled faults) used to evaluate anomaly-scoring Precision, Recall, and F1 |

---

## 4. All 9 Planted Faults (F1–F9) & How We Handle Them

| ID | Fault | Where | Deterministic Type | What Our Factory Did |
|---|---|---|---|---|
| **F1** | Byte-identical re-delivery under new filename | `sales_events/B006` (dup of `B002`) | `SOURCE_DATA` | SHA-256 matched `B002` → `ctl_batch_manifest.status = SKIPPED_DUPLICATE`, 0 rows added to Bronze, exception raised |
| **F2** | New column `channel` added mid-stream | `sales_events/B003–B005` | `SOURCE_DATA` | Profiled as `SCH_001` warning, captured in `_rescued_data` **and** nullable column `channel`, exception raised for schema evolution approval |
| **F3** | Late events, valid corrections & stale updates | `products/B004` (1 stale), `sales_events/B004` (late), `B005` (10 corrections, 5 stale) | `SOURCE_DATA` | Latest-wins Delta `MERGE` updated the 10 newer corrections and safely ignored 1 + 5 stale rows as `superseded_stale` |
| **F4** | Malformed values (blank name, expiry<mfg, bad price, qty<=0, bad `event_ts`, bad license, bad amount) | `products/B002,B003,B004`, `sales_events/B003,B004` | `SOURCE_DATA` | Quarantined with exact `rule_id`, description, and full raw JSON payload (10 products + 36 sales) |
| **F5** | Orphan `product_id` missing from product master | `sales_events/B003` (15), `B005` (10) | `DOWNSTREAM_DEPENDENCY` | Quarantined under `SAL_005` checking live `silver_products` as of that batch (25 sales) |
| **F6** | Batch delivered ~26 hours late (`1560 min` vs `120 min` SLA) | `sales_events/B004` | `DOWNSTREAM_DEPENDENCY` | Caught by `FRS_001`; flagged critical (`risk_score=100.0`, `$15.97M` batch delayed) |
| **F7** | Simulated transient storage read timeout | `sales_events/B002` attempt 1 | `TRANSIENT_TECHNICAL` | Retry loop failed attempt 1 (`WARN` logged), succeeded attempt 2 (`attempt=2` in manifest, exception marked `RESOLVED`) |
| **F8** | Legacy control total mismatch | `products/B003` (`-2` rows), `sales_events/B005` (`-$18,450.75`) | `SOURCE_DATA` | Recorded in `recon_control`; `products/B003` fails `REC_001` (`within_tolerance=false`); `sales_events/B005` (`0.1387%`, inside `0.5%` `REC_002` tolerance) still surfaced for exact-match review |
| **F9** | Exact duplicate rows inside one file | `products/B002` (2), `sales_events/B004` (12) | `SOURCE_DATA` | In-batch dedupe kept 1 row (latest timestamp), counted extras as `superseded_dup` |

> **Key Responsible-AI rule:** Classification (`SOURCE_DATA`, `DOWNSTREAM_DEPENDENCY`, `TRANSIENT_TECHNICAL`), priority, and risk score are **100% deterministic SQL/Python**. The LLM never decides types or invents numbers — it only explains stored JSON evidence.

---

## 5. How Both Sources Are Ingested Together (Order Matters!)

Because `sales_events` rule `SAL_005` checks whether `product_id` exists in `silver_products` **at that moment**:

```text
B001: products  ──►  B001: sales_events
B002: products  ──►  B002: sales_events   (F7 retry on sales B002)
B003: products  ──►  B003: sales_events   (F2 channel appears; 15 orphans vs current silver_products)
B004: products  ──►  B004: sales_events   (F6 26h lag; F3 stale product ignored)
B005: products  ──►  B005: sales_events   (10 valid corrections updated, 5 stale ignored, 10 orphans)
B006:                sales_events         (SHA-256 == B002 → SKIPPED_DUPLICATE, NOT loaded)
```

For **every** dataset-batch in `B001–B005`, this exact **5-term conservation equation** holds:
```text
bronze_rows = inserted + updated + quarantined + superseded_dup + superseded_stale
```

| Dataset | Batch | Bronze | Inserted | Updated | Quarantined | Dup | Stale | Balanced |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| `products` | B001 | 120 | 120 | 0 | 0 | 0 | 0 | `true` |
| `products` | B002 | 39 | 10 | 25 | 2 | 2 | 0 | `true` |
| `products` | B003 | 28 | 8 | 15 | 5 | 0 | 0 | `true` |
| `products` | B004 | 22 | 6 | 12 | 3 | 0 | 1 | `true` |
| `products` | B005 | 14 | 4 | 10 | 0 | 0 | 0 | `true` |
| **Products Total** | | **223** | **148** | **62** | **10** | **2** | **1** | **`148+62+10+2+1=223`** |
| `sales_events` | B001 | 600 | 600 | 0 | 0 | 0 | 0 | `true` |
| `sales_events` | B002 | 700 | 700 | 0 | 0 | 0 | 0 | `true` |
| `sales_events` | B003 | 800 | 765 | 0 | 35 | 0 | 0 | `true` |
| `sales_events` | B004 | 762 | 734 | 0 | 16 | 12 | 0 | `true` |
| `sales_events` | B005 | 665 | 640 | 10 | 10 | 0 | 5 | `true` |
| **Sales Total** | | **3,527** | **3,439** | **10** | **61** | **12** | **5** | **`3439+10+61+12+5=3527`** |

---

## 6. Architecture, Repo Structure & Job Flow

### Four Unity Catalog Schemas (catalog: `manasadevi_j`)
1. **`pharma_migration`** (Control & Observability): volume `raw_data`, `ctl_*`, `batch_history`, `run_log`, `dq_results`, `recon_results`, `recon_control`, `anomaly_scores`, `scoring_eval`, `exceptions`, `action_audit`, `validation_results`
2. **`bronze`** (Append-only Raw Evidence): `bronze_products`, `bronze_sales_events`
3. **`silver`** (Clean, Typed, Deduped): `silver_products`, `silver_sales_events`, `quarantine_records`
4. **`gold`** (Analytics & Views): `gold_dim_product`, `gold_fact_sales`, `gold_pipeline_health` (view), `gold_business_impact` (view)

*Cross-schema discipline:* Every notebook reads 5 schema widgets + `volume_root` and builds fully qualified names using `T(layer, table)` (e.g., `T("bronze", "bronze_products")` → `` `manasadevi_j`.`bronze`.`bronze_products` ``). Never relies on `USE SCHEMA`.

### Shared Helper Library (`src/factory_lib.py`)
| Function | What it does |
|---|---|
| `read_factory_params(dbutils)` | Reads & validates all 6 required bundle widgets (`catalog`, 4 schemas, `volume_root`) |
| `make_table_resolver(params)` | Returns `T(layer, table)` for safe three-part Unity Catalog names |
| `get_run_id(dbutils)` | Uses Lakeflow Job `run_id` when running as a job, else generates `manual-<uuid>` |
| `sha256_file(path)` | Computes file SHA-256 digest for idempotency & duplicate-delivery detection (F1) |
| `sql_literal(value)` | Safely quotes/escapes scalars for Spark SQL statements |
| `log_run(...)` | Appends structured audit row (`run_id`, `batch_id`, `step`, `level`, `message`, `attempt`, `ts`, `details` JSON) to `run_log` |
| `upsert_exception(...)` | Idempotent `MERGE` into `exceptions` keyed by `exception_id` (preserves cached `ai_summary` and `RESOLVED` status) |

### Lakeflow Job (`resources/jobs.yml` → `pharma_migration_factory_job`)
All 10 notebooks run sequentially on **Serverless** compute (retries enabled on `bronze_ingest`):

| # | Notebook | What it does (inputs → outputs) |
|---|---|---|
| **00** | `00_setup.ipynb` | Creates schemas/volume (`IF NOT EXISTS`) & all Delta tables (raw `STRING` columns in Bronze so malformed data never silently turns NULL) |
| **01** | `01_load_data.ipynb` | Verifies all 6 control CSVs + 5 product CSVs + 6 sales JSONLs exist in `volume_root` (**never regenerates data**) & seeds `ctl_*` + `batch_history` |
| **02** | `02_profile.ipynb` | Profiles row counts, null rates, and columns per file; detects new column `channel` vs `B001` baseline (`SCH_001` / F2 warning in `run_log`) |
| **03** | `03_bronze_ingest.ipynb` | Computes SHA-256 per file; skips `B006` (F1); runs exponential backoff retry loop on `B002` (F7); captures unexpected `channel` in `_rescued_data` (F2); appends raw rows + `_batch_id`, `_source_file`, `_ingested_at`, `_row_hash` |
| **04** | `04_silver_merge.ipynb` | Loops `products B00k` then `sales_events B00k`; skips already-merged batches (I2 idempotency); in-batch dedupe (`superseded_dup`); runs `ctl_rule_catalog` rules in `rule_id` order (`quarantine_records`, `dq_results`); classifies `inserted/updated/superseded_stale`; latest-wins Delta `MERGE`; writes 5-term balance to `recon_results` |
| **05** | `05_gold_build.ipynb` | Builds `gold_dim_product` (148) and `gold_fact_sales` (3,439, enriched with `product_name`, `dosage_form`, keeping customer attributes + lineage); builds views `gold_pipeline_health` & `gold_business_impact`; computes & logs Gold SHA-256 hash (`fact_hash`) |
| **06** | `06_dq_reconcile.ipynb` | Populates `recon_control` vs `ctl_legacy_control_totals` (F8); checks freshness lag (`FRS_001` / F6); checks `_rescued_data` (`SCH_001` / F2); upserts deterministic exceptions for F1–F9 with SQL-computed `value_at_risk_usd` & evidence JSON |
| **07** | `07_exceptions_scoring.ipynb` | Fits median/MAD baseline on `batch_history`; evaluates thresholds `20..60` (saves Precision/Recall/F1 to `scoring_eval`); scores active batches using **one-sided** robust z-score on error/lag rates (`max(0, z)`) and two-sided `abs(z)` on `row_count`; sets `priority = risk_score * max(value_at_risk_usd, 1) * criticality_weight`; creates `PENDING` rows in `action_audit` |
| **08** | `08_ai_incident.ipynb` | Calls `ai_query('system.ai.claude-sonnet-5-5', prompt)` on top uncached exceptions (capped `<=25`, cached by `evidence_hash`); runs deterministic regex **numbers-grounding check (`I5`)** comparing every number in AI output against evidence JSON → writes `PASS` or `FAIL` |
| **09** | `09_validation_trace.ipynb` | Evaluates & stores **Invariants I1–I5** in `validation_results`, traces sample happy record (`E-B001-00001`) Bronze → Silver → Gold + sample quarantined record (`E-B003-00649`) |

---

## 7. Complete Table Dictionary (What Every Table Contains)

### Schema: `pharma_migration` (Control & Ops)
| Table | Rows | Key Contents |
|---|---:|---|
| `ctl_dataset_config` | 2 | Metadata for `products` and `sales_events` (`format`, `business_key`, `change_ts_col`, `landing_path`, `sla_lag_minutes`, `criticality_weight`) |
| `ctl_rule_catalog` | 16 | All SQL DQ rules (`PRD_*`, `SAL_*`, `SCH_001`, `FRS_001`, `REC_001..002`) |
| `ctl_batch_manifest` | 11 | One row per file: SHA-256 hash, row count, `status` (`SILVER_MERGED` or `SKIPPED_DUPLICATE`), `attempt` (`B002=2`) |
| `ctl_legacy_control_totals` | 10 | Expected row counts & dollar totals reported by legacy ERP/distributor |
| `ctl_delivery_schedule` | 11 | Expected vs actual arrival timestamps & SLA (`120 min`) |
| `ctl_fault_injection` | 1 | Simulated F7 transient error config (`sales_events/B002`, fail 1 attempt) |
| `batch_history` | 60 | Labelled historical batches (30/dataset, 6 faults) for anomaly-scoring evaluation |
| `run_log` | ~60+ | Structured audit log of every step, retry warning, drift warning, and Gold hash |
| `dq_results` | ~65+ | Rule-level `checked`, `failed`, `pass_rate` per dataset & batch |
| `recon_results` | 10 | 5-term conservation balance per batch (`bronze_rows`, `inserted`, `updated`, `quarantined`, `superseded_dup`, `superseded_stale`, `balanced`) |
| `recon_control` | 10 | Legacy reconciliation (`source_rows`, `control_row_count`, `rows_diff`, `amount_diff`, `within_tolerance`, `rule_id`) |
| `anomaly_scores` | 10 | Batch `features` JSON, `z_scores` JSON, `risk_score` (0–100), `is_anomaly` |
| `scoring_eval` | 5 | Thresholds `20..60` → `tp`, `fp`, `fn`, `tn`, `precision`, `recall`, `f1`, `selected` |
| `exceptions` | 19 | Deterministic F1–F9 incidents with `affected_records`, `value_at_risk_usd`, `risk_score`, `priority`, `evidence` JSON, `evidence_hash`, `ai_summary`, `grounding_check` (`5 PASS`, `1 FAIL`), `status` (`18 OPEN`, `1 RESOLVED`) |
| `action_audit` | 18 | Human approval queue (`action_id`, `exception_id`, `proposed_action`, `mode`, `status`, `approver`, `decided_at`, `result` JSON) |
| `validation_results` | 5 / run | Proof rows for Invariants **I1–I5** (`passed=true` for all 5) |

### Schema: `bronze`
| Table | Rows | Key Contents |
|---|---:|---|
| `bronze_products` | 223 | Raw CSV columns as `STRING` + `_batch_id`, `_source_file`, `_ingested_at`, `_row_hash`, `_rescued_data` |
| `bronze_sales_events` | 3,527 | Raw JSONL fields as `STRING` + `channel` + `_batch_id`, `_source_file`, `_ingested_at`, `_row_hash`, `_rescued_data` (`{"channel": "..."}` on B003–B005) |

### Schema: `silver`
| Table | Rows | Key Contents |
|---|---:|---|
| `silver_products` | 148 | Clean, typed (`DATE`, `DOUBLE`, `TIMESTAMP`), deduped latest-wins product master |
| `silver_sales_events` | 3,439 | Clean, typed (`INT`, `DOUBLE`, `TIMESTAMP`), deduped, referentially valid sales events |
| `quarantine_records` | 71 | 10 products + 61 sales — exact `rule_id`, `reason`, and full `raw_payload` JSON |

### Schema: `gold` (Analytics Layer — What Business Consumes)
| Object | Type / Rows | Why It Exists |
|---|---|---|
| `gold_dim_product` | Table (**148**) | Clean product dimension for BI & reporting, retaining lineage (`_batch_id`, `_source_file`, `_row_hash`) |
| `gold_fact_sales` | Table (**3,439**) | Clean sales fact joined with `product_name` & `dosage_form`, keeping embedded customer attributes (`customer_id`, `customer_type`, `license_no`, `region`), `channel`, and full lineage |
| `gold_pipeline_health` | View (**11**) | Joins `ctl_batch_manifest` + `recon_results` so dashboards read attempts, status, 5-term balance, and quarantine rate in one query |
| `gold_business_impact` | View | Aggregates sales revenue & units by `region`, `channel`, and `customer_type` |

---

## 8. The 5 Invariants & Verified Results

| ID | Guarantee | Latest Result |
|---|---|---|
| **I1** | No silent loss (`bronze = ins + upd + quar + dup + stale`) | **PASS** — 10/10 batches balanced, 0 unbalanced |
| **I2** | Idempotent re-run (identical counts & Gold hash) | **PASS** — 2 full job runs, 1 unique Gold hash (`9ee23ebee6c4c615...`) |
| **I3** | Legacy control reconciliation (`recon_control`) | **PASS** — 10 rows checked, 2 `F8` exceptions raised |
| **I4** | End-to-end record trace (Bronze → Silver → Gold) | **PASS** — `E-B001-00001` identical `_row_hash` across all 3 layers + `E-B003-00649` traced to quarantine (`SAL_005`) |
| **I5** | AI grounding check (every number in evidence JSON) | **PASS** — 6 summaries audited (`5 PASS`, `1 FAIL` caught on `$15.97M` rounded from `15972777.93`) |

**Anomaly Scoring Evaluation (`scoring_eval` on 60 labelled historical batches):**
- Threshold **`20.0`** *(selected)*: **TP=6, FP=0, FN=0, TN=54 → Precision=1.00, Recall=1.00, F1=1.00**
- One-sided scoring fixed ultra-clean batches: `sales_events/B001 = 8.77`, `B002 = 0.47`, `B005 = 10.76`, `products/B005 = 16.56` (all `<20`, not flagged!), while faulted batches stand out (`products B002–B004 = 100`, `sales B004 = 100`, `sales B003 = 49.55`, `products B001 full load = 52.23`).

---

## 9. AI/BI Dashboard — Every Widget Explained

**Dashboard:** `[dev manasadevi_j] DE-058 Pharma Migration Factory` (ID: `01f1fb7953771c808a852cc359683994`)
**Theme:** Clean slate (`#F7F8FA` / `#FFFFFF`) with severity colors: **Red** (`#B42318`) = critical/breach, **Orange** (`#DC6803`) = high, **Blue** (`#2E6DA4`) = moderate, **Grey** (`#98A2B3`) = normal.

### Page 1: `Pipeline Health & DQ`
| Widget | Source Query | What It Tells You |
|---|---|---|
| `hdr_health` | Text header | Title + color severity key |
| `kpi_bronze` | `ds_kpis` | Total Bronze rows loaded (`223 + 3,527 = 3,750`, proving `B006` skipped) |
| `kpi_gold` | `ds_kpis` | Total curated Gold rows (`148 + 3,439 = 3,587`) |
| `kpi_quar` | `ds_kpis` | Total quarantined rows (`71` — held safely, zero silent loss) |
| `tbl_health` | `gold_pipeline_health` | Batch status, `ingest_attempts` (`B002 = 2`, proving **F7** retry!), 5-term breakdown, `balanced = true` (**I1**) |
| `tbl_dq` | `dq_results` | Every rule's checked/failed count and pass % sorted worst-first |
| `bar_quar` | `quarantine_records` | Quarantined rows by rule (`SAL_005 = 25`, `SAL_002 = 12`, `SAL_004 = 10`, `SAL_003 = 8`, `SAL_006 = 6`, `PRD_004 = 5`, `PRD_003 = 3`, `PRD_002 = 2`) |

### Page 2: `Exceptions, Risk & Recon`
| Widget | Source Query | What It Tells You |
|---|---|---|
| `hdr_exc` | Text header | Page title + severity guidance (`20+` = anomaly) |
| `kpi_open_exc` | `ds_kpis` | Open exceptions count (`18`; `F7` already auto-`RESOLVED`) |
| `kpi_var` | `ds_kpis` | Total USD exposure summed across all open exceptions (`~$17.5M`, dominated by the delayed `B004` batch `$15.97M`) |
| `bar_anom` | `anomaly_scores` | One-sided risk score per batch, tiered into Critical/High/Moderate/Normal |
| `bar_lag` | `ctl_delivery_schedule` | Arrival lag vs 120-min SLA — immediately highlights `sales_events B004` (**1,560 min** breach!) |
| `tbl_exceptions` | `exceptions` | Prioritized exception queue showing type, rule, value at risk, risk score, priority, and AI grounding status |
| `tbl_recon_ctrl` | `recon_control` | Legacy control diffs (`products B003` `-2` rows, `sales B005` `-$18,450.75`) |
| `tbl_scoring_eval` | `scoring_eval` | Precision/Recall/F1 proof table on 60 historical batches |

---

## 10. Streamlit Operations App (`pharma-migration-ops`) — Every Tab Explained

**URL:** `https://pharma-migration-ops-7474644116043573.aws.databricksapps.com`
**Security:** App Service Principal (`b1913efe-7bb3-4f81-bcfa-4e03a8a366e4`) has **read-only** access to all 4 schemas and **`MODIFY` only on `action_audit`**.

### Tab 1: `Exceptions`
- **KPI Strip:** Open exceptions (`18`), Value at risk (`USD`), Quarantined records (`71`), AI grounding (`5 pass / 1 fail`).
- **Batch risk scores chart (Altair):** Color-coded bars (Red `70+`, Orange `40–69`, Blue `20–39`, Grey `<20`) with dashed **threshold line at `20`**.
- **Filters:** Narrow by Exception type (`SOURCE_DATA`, `DOWNSTREAM_DEPENDENCY`, `TRANSIENT_TECHNICAL`), Status (`OPEN`, `RESOLVED`), or AI grounding (`PASS`, `FAIL`, `Not run`).
- **Exception queue table:** Interactive progress bar on `risk_score`, formatted dollar exposure, sorted highest `priority` first.

### Tab 2: `Exception review`
- Pick **any** exception from the dropdown to inspect:
  - **KPI Strip:** Type, Rule, Risk score, Value at risk & affected rows.
  - **AI Explanation card:** Green banner if **Grounding check passed** (e.g., `EXC-F4-sales_events-B003-SAL_002`), **Red banner if failed** (`EXC-F6-sales_events-B004` — caught `$15.97M` rounded from `15972777.93`!). Displays `Summary`, `Likely cause`, and `Recommended next action`.
  - **Evidence JSON:** The exact SQL/Python-computed numbers fed to the LLM.
  - **Feature z-scores chart:** Bar chart showing *why* that batch scored high (e.g., `arrival_lag_min = 20.0`, `reject_rate = 8.37`).
  - **Quarantined records sample:** Up to 20 actual bad rows (`record_key`, `reason`, `raw_payload`) tied to that rule.

### Tab 3: `Approvals` *(What Approve / Reject Does)*
- Shows the `action_audit` governance queue (`18 PENDING` actions generated deterministically by `07_exceptions_scoring`).
- When a human reviewer selects a `PENDING` action, enters their **Approver email** + **Decision note**, and clicks:
  - **Approve** → runs SQL `UPDATE` on `manasadevi_j.pharma_migration.action_audit` setting `status = 'APPROVED'`, `approver`, `decided_at = current_timestamp()`, and `result` JSON (decision, note, timestamp, proposed action, `would_modify_tables: false`).
  - **Reject** → same audit trail, setting `status = 'REJECTED'`.
- **Why this matters:** No automated LLM or UI button can silently alter or delete Bronze/Silver/Gold data — every human decision is recorded immutably in Unity Catalog for pharma compliance audit!

### Tab 4: `Lineage and checks`
- **Record trace:** Enter any `event_id` (default `E-B001-00001`) to verify its exact `_batch_id`, `_source_file`, and `_row_hash` match end-to-end across `bronze_sales_events` → `silver_sales_events` → `gold_fact_sales`.
- **Invariants I1–I5:** Live latest `validation_results` table proving all 5 checks passed.
- **Five-term conservation (`recon_results`)** & **Scoring evaluation (`scoring_eval`)** side by side.
