# DE-058 — Historical Data Migration Factory (Pharmaceuticals)

A metadata-driven, zero-silent-loss Databricks lakehouse migration factory built with **Declarative Automation Bundles**, **Unity Catalog (4 schemas)**, **Serverless Lakeflow Jobs**, **AI/BI Dashboards**, **Databricks Apps (Streamlit)**, and **grounded AI incident explanations** (`system.ai.claude-sonnet-5-5`).

## Problem & Approach
Legacy pharmaceutical ERP product extracts (CSV) and distributor sales event feeds (JSONL) exhibit duplicates, schema drift, malformed values, orphan foreign keys, stale out-of-order updates, late arrivals, transient read errors, and legacy control-total mismatches.

This factory profiles, ingests, deduplicates, validates, reconciles, scores anomalies, explains incidents with evidence-grounded AI, and routes safe `DRY_RUN` approvals through a least-privilege Streamlit console.

## Architecture
See [docs/architecture.md](docs/architecture.md) for full Mermaid diagrams.

- **Catalog:** `manasadevi_j`
  - `pharma_migration` (control & observability): volume `raw_data`, `ctl_*`, `batch_history`, `run_log`, `dq_results`, `recon_results`, `recon_control`, `anomaly_scores`, `scoring_eval`, `exceptions`, `action_audit`, `validation_results`
  - `bronze`: `bronze_products`, `bronze_sales_events` (append-only, raw strings, `_batch_id`, `_source_file`, `_ingested_at`, `_row_hash`, `_rescued_data`)
  - `silver`: `silver_products`, `silver_sales_events`, `quarantine_records`
  - `gold`: `gold_dim_product`, `gold_fact_sales`, views `gold_pipeline_health`, `gold_business_impact`
- **No PATs:** OAuth via Databricks CLI profile `hackathonn` (bundle target `hackathon`).
- **No hard-coded schemas:** Bundle variables `catalog`, `control_schema`, `bronze_schema`, `silver_schema`, `gold_schema`, `volume_root` passed as job parameters; all SQL uses `T(layer, table)` three-part names.

## Setup & Reproduce (Windows PowerShell)
```powershell
# 1. One-time OAuth login
databricks auth login --host https://diggibyte.databricks.com --profile hackathonn
databricks current-user me -p hackathonn

# 2. Validate, deploy (Job + Dashboard + App), and run end-to-end
.\dev.ps1 validate
.\dev.ps1 deploy
.\dev.ps1 run
```
To re-run idempotency verification, simply execute `.\dev.ps1 run` a second time; `09_validation_trace` proves identical row counts and Gold hash (`I2`).

## Live Workspace Artifacts
- **Lakeflow Job:** `[dev manasadevi_j] pharma_migration_factory_job` (run `439912314243312` — all 10 tasks `SUCCESS`)
- **AI/BI Dashboard (published):** `[dev manasadevi_j] DE-058 Pharma Migration Factory` (`01f1fb7953771c808a852cc359683994`)
- **Databricks App (Streamlit):** https://pharma-migration-ops-7474644116043573.aws.databricksapps.com

## Verified Results & Invariants
| Check | Result |
|---|---|
| `bronze_products` / `bronze_sales_events` | **223** / **3,527** (`B006` skipped as `SKIPPED_DUPLICATE` — F1) |
| `silver_products` / `silver_sales_events` | **148** / **3,439** |
| `quarantine_records` | **10 products** / **61 sales** (9/9 rule-batch rows exact match vs reference) |
| `gold_dim_product` / `gold_fact_sales` | **148** / **3,439** (0 duplicate keys) |
| **I1** No silent loss (5-term equation) | **PASS** — 10/10 batches balanced in `recon_results` |
| **I2** Idempotency | **PASS** — 2 full runs, 1 unique Gold hash (`9ee23ebee6c4c615...`) |
| **I3** Legacy control totals (`recon_control`) | **PASS** — `products/B003` `-2` rows (`REC_001`); `sales_events/B005` `-$18,450.75` (`0.1387%`, flagged F8) |
| **I4** Record trace | **PASS** — `E-B001-00001` traced Bronze → Silver → Gold + `E-B003-00649` quarantined |
| **I5** AI grounding check | **PASS** — 6 summaries (`5 PASS`, `1 v1 FAIL` caught honestly on `$15.97M`) |
| Anomaly scoring (`scoring_eval`, 60 batches) | Threshold **`20.0`** → **TP=6, FP=0, FN=0, TN=54 (P=1.00, R=1.00, F1=1.00)** |

## Requirement Mapping
| Requirement | Implementation |
|---|---|
| Metadata-driven config & rules | `01_load_data.ipynb`, `ctl_dataset_config`, `ctl_rule_catalog` |
| Profiling & schema drift (F2) | `02_profile.ipynb`, `03_bronze_ingest.ipynb` (`_rescued_data`, `SCH_001`) |
| Duplicate delivery (F1) & retry (F7) | `03_bronze_ingest.ipynb` (`ctl_batch_manifest`, `run_log`) |
| Dedupe (F9), DQ/orphan (F4/F5), stale MERGE (F3) | `04_silver_merge.ipynb` (`quarantine_records`, `recon_results`) |
| Curated Gold & BI views | `05_gold_build.ipynb` (`gold_*`) |
| Control recon (F8) & freshness (F6) | `06_dq_reconcile.ipynb` (`recon_control`, `FRS_001`, `exceptions`) |
| Anomaly scoring & P/R/F1 evaluation | `07_exceptions_scoring.ipynb` (`anomaly_scores`, `scoring_eval`, `action_audit`) |
| Grounded AI incident summaries | `08_ai_incident.ipynb` (`ai_query`, regex grounding validator) |
| Invariants I1–I5 & trace | `09_validation_trace.ipynb` (`validation_results`) |
| BI Dashboard & Approval App | `resources/dashboard.lvdash.json`, `app/app.py` |

## Responsible AI & Limitations
- SQL/Python compute **all** numbers; `system.ai.claude-sonnet-5-5` only explains stored evidence JSON (budget-protected: cached by `evidence_hash`, max 25 calls/run).
- Every AI summary is verified by a deterministic numbers-grounding check (`PASS`/`FAIL`); `FAIL` summaries display as **UNVERIFIED** in the UI.
- All remediation actions are `PENDING` / `DRY_RUN` by default; the app service principal has `MODIFY` **only** on `action_audit`.
- See [docs/assumptions.md](docs/assumptions.md), [docs/feature_audit.md](docs/feature_audit.md), [docs/decisions.md](docs/decisions.md), and [docs/test_evidence.md](docs/test_evidence.md).
- Synthetic data only; DBU cost estimates and Genie are out of scope for this time-boxed build.
