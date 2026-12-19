# Demo Video Script — DE-058 Pharma Historical Data Migration Factory (~5 min)

## Pre-Record Checklist (do this 2 min before hitting Record)
Open these 4 browser tabs in order:
1. **Lakeflow Job Run (all 10 tasks green):**
   `https://dbc-a1adf718-02a7.cloud.databricks.com/?o=7474644116043573#job/1012457540720203/run/439912314243312`
2. **AI/BI Dashboard (published):**
   Dashboard `[dev manasadevi_j] DE-058 Pharma Migration Factory` (ID: `01f1fb7953771c808a852cc359683994`)
   - *Make sure the SQL warehouse `manasadevi_j` (`af4e40081cabf387`) is warm so charts load instantly!*
3. **Databricks App (`pharma-migration-ops`):**
   `https://pharma-migration-ops-7474644116043573.aws.databricksapps.com`
   - *Pre-select Tab 1 (`Exceptions`), verify it loads cleanly.*
4. **Repo / Architecture Diagram (optional opening slide or `docs/architecture.md`):**
   `hackathon-de/docs/architecture.md` (or your slide deck from `submission/deck_outline.md`)

**Also confirm before recording:**
- Zoom browser to **110–125%** so numbers & tables are crystal clear on video.
- Close unrelated tabs/notifications; do **not** show `.env` or `~/.databrickscfg`.
- Pick ONE `PENDING` action in Tab 3 (`Approvals`) to click **Approve** live (don't approve all beforehand!).

---

## Shot-by-Shot Script (Target: 4:30 – 5:00 minutes)

### Scene 1 — Opening & Problem Statement (0:00 – 0:40)
- **Show:** Architecture diagram (`docs/architecture.md`) or Title Slide (`submission/deck_outline.md`).
- **Say:**
  > "Hi, I'm Manasadevi. This is **DE-058: Pharma Historical Data Migration Factory**.
  > We're migrating two messy legacy sources — ERP product extracts (CSV) and distributor sales events (JSONL) — into a governed Databricks lakehouse across four Unity Catalog schemas: `pharma_migration` (control), `bronze`, `silver`, and `gold`.
  > In pharma, silent data loss isn't acceptable. Our factory is **metadata-driven**, **100% serverless**, authenticates via **OAuth with zero PATs**, and accounts for every single input row."

### Scene 2 — Lakeflow Job & Zero-Code Metadata Architecture (0:40 – 1:25)
- **Show:** **Tab 1 — Lakeflow Job** (`pharma_migration_factory_job`, run `439912314243312`).
- **Hover/click:** Show the DAG of 10 sequential notebooks: `00_setup` → `01_load_data` → `02_profile` → `03_bronze_ingest` (retries enabled) → `04_silver_merge` → `05_gold_build` → `06_dq_reconcile` → `07_exceptions_scoring` → `08_ai_incident` → `09_validation_trace`.
- **Say:**
  > "Everything is deployed as a **Declarative Automation Bundle** (`.\dev.ps1 deploy`) and parameterized — zero hard-coded catalog or schema names.
  > Notice all 10 tasks succeeded on serverless compute. Rules and dataset configs live in `ctl_dataset_config` and `ctl_rule_catalog`, not hard-coded in notebooks.
  > And `products` batch *k* always runs before `sales_events` batch *k*, so referential check `SAL_005` sees the product master as of that exact moment."

### Scene 3 — AI/BI Dashboard: Health, Faults & Conservation Balance (1:25 – 2:30)
- **Show:** **Tab 2 — AI/BI Dashboard**, Page 1 (**Pipeline Health & DQ**).
- **Point to:**
  - KPIs: **3,750 Bronze rows** (`223` products + `3,527` sales; `B006` skipped as duplicate **F1**), **3,587 Gold rows** (`148` products + `3,439` sales), **71 quarantined records** (`10` products + `61` sales).
  - Table `Pipeline Health, Retries & 5-Term Balance`:
    - Show `balanced = true` on **all 10 batches** (`bronze = inserted + updated + quarantined + superseded_dup + superseded_stale`).
    - Point to `sales_events/B002` **`Attempts = 2`** (transient storage failure **F7** recovered automatically on retry).
  - Bar chart `Quarantined rows by rule`: `SAL_005` (25 orphan products, **F5**), `SAL_002` (12 negative qty), `SAL_004` (10 bad licenses), `SAL_003` (8 bad timestamps), `SAL_006` (6 amount mismatches), `PRD_004`/`003`/`002` (**F4**).
- **Switch to Page 2 (`Exceptions, Risk & Recon`):**
  - Point to **Delivery Freshness Lag**: `sales_events/B004` breached the 120-min SLA by arriving **1,560 minutes (26 hours) late (F6)**.
  - Point to **Legacy Control Reconciliation (`recon_control`)**: `products/B003` is missing **2 rows** (`28` vs `30`, `REC_001` FAIL, **F8**); `sales_events/B005` has a **`-$18,450.75`** variance (`0.1387%`, inside `0.5%` rule tolerance yet surfaced for exact-match review).
  - Point to **Scoring Evaluation (`scoring_eval`)**: on 60 labelled historical batches, threshold **20.0** achieves **Precision 1.00, Recall 1.00, F1 1.00**.

### Scene 4 — Operations App: Anomaly Risk, Grounded AI & Safe Approvals (2:30 – 4:05)
- **Show:** **Tab 3 — Streamlit Databricks App** (`pharma-migration-ops`).
- **Tab `Exceptions` (25s):**
  - Show KPI strip (`18 open exceptions`, value at risk, `71 quarantined`, `5 pass / 1 fail` AI grounding).
  - Point to **Batch risk scores** bar chart: one-sided robust z-score keeps clean batches **below 20** (`sales_events/B002 = 0.47`), while faulted batches stand out in red/orange (`49.55–100.0`).
  - Filter once (e.g., `AI grounding = PASS` or `FAIL`) to show interactivity.
- **Tab `Exception review` (40s):**
  - First select **`EXC-F4-sales_events-B003-SAL_002`** → show **green `Grounding check passed`** banner (every number in the AI summary appears verbatim in SQL evidence JSON) + **feature z-score bar chart** (`reject_rate` spike) + **actual quarantined sample rows**.
  - Next select **`EXC-F6-sales_events-B004`** → show **red `Grounding check failed`** banner!
  - **Say (huge reviewer score point!):**
    > "This is why we validate AI outputs deterministically. `claude-sonnet-5-5` summarized `15972777.93` as `$15.97M`, and our regex grounding check immediately flagged it **UNVERIFIED**. SQL/Python compute all numbers; the LLM only explains evidence, cached by `evidence_hash` so we spent pennies out of our $40 budget."
- **Tab `Approvals` (30s):**
  - Show the `action_audit` table with `PENDING` items.
  - Pick one action, keep your email + decision note, click **`Approve`** live!
  - **Say:**
    > "For pharma governance, nothing modifies production data automatically. The app's service principal is read-only across all four schemas and only has `MODIFY` on `action_audit`, so every human decision is recorded immutably."

### Scene 5 — End-to-End Trace, Idempotency & Close (4:05 – 4:50)
- **Show:** Tab **`Lineage and checks`** inside the app.
- **Do:**
  - Leave `E-B001-00001` in **Record trace** — point out the exact same `_row_hash` matching across **Bronze → Silver → Gold**.
  - Point to **Invariants I1 to I5** — all **5 = `true`**! Highlight **I2**: *"2 full job runs recorded, 1 identical Gold hash (`9ee23ebee6c4c615...`)."*
- **Close:**
  > "To recap: zero silent data loss across all 10 batches, all 9 planted faults F1–F9 detected deterministically, idempotent re-runs proven by hash, 1.00 F1 anomaly scoring, responsible AI grounding checks catching rounding drift, a live published AI/BI dashboard, and a least-privilege approval console — reproducible from a single `.\dev.ps1 run`. Thank you!"

---

## Backup Evidence Files (for Q&A or judges)
- [README.md](../README.md) — setup, architecture, requirement mapping
- [docs/architecture.md](../docs/architecture.md) — Mermaid diagrams
- [docs/test_evidence.md](../docs/test_evidence.md) — timestamped verification log
- [docs/feature_audit.md](../docs/feature_audit.md) — docs-first verification (R1–R10)
- [docs/assumptions.md](../docs/assumptions.md) — formulas, `REC_002` tolerance nuance, limitations
- [docs/DE-058_Complete_Walkthrough.md](../docs/DE-058_Complete_Walkthrough.md) — full deep-dive guide
