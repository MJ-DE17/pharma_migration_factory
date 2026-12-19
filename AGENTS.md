
# AGENTS.md - DE-058 Historical Data Migration Factory (Pharmaceuticals)

You are helping ONE participant build a hackathon solution alone, in a hard time box.
Read this file fully, then read the skills in `.agents/skills/` before writing code.

## 1. Mission
Build a small, working, metadata-driven lakehouse "migration factory": profile, migrate and
reconcile legacy pharma datasets into a governed Databricks lakehouse (Bronze/Silver/Gold),
with data-quality rules, anomaly/risk scoring, an AI incident explanation grounded in run evidence,
a BI dashboard, and a small approval app. Demonstrate ONE happy path and ONE injected failure.
Reviewers are an AI agent plus humans: correctness, robustness, clarity of the data-engineering
part (55%), cross-domain integration, responsible AI use, business benefit, reproducibility.

## 2. Hard facts (do not change)
- Workspace: https://diggibyte.databricks.com (if CLI login fails, try the dbc-a1adf718-02a7.cloud.databricks.com host)
- Catalog: `manasadevi_j` (only place data may live). Schema: `pharma_migration` (create it).
- SQL warehouse: `manasadevi_j` (serverless 2X-Small). Compute: serverless only.
- AI models (call by name): `system.ai.claude-sonnet-5-5` (default), `system.ai.claude-haiku-5-5` (cheap classify),
  `system.ai.claude-opus-5-5` / `gpt-6-3-astra` (avoid, expensive).
- AI budget: 40 USD total (models + AI functions + Genie). Blocked when reached. See skill `ai-usage-and-budget`.
- Access to the workspace ENDS at 3:30 PM IST on 19 Dec 2026. Export everything before 3:15 PM.
- Synthetic data only. No real customer, employee or production data. No client code or schemas.
- NO personal access token is available. Auth is OAuth via the Databricks CLI. NEVER ask for, create or store a PAT.
  See skill `databricks-cli-auth-no-pat`.
- Shell is Windows PowerShell. Use PowerShell syntax (`.\dev.ps1 validate`), not bash.

## 3. Non-negotiable engineering rules
1. DOCS FIRST. Model memory of Databricks is stale. Before using any Databricks feature, follow skill
   `databricks-docs-first`: read current official docs, record it in `docs/feature_audit.md`, smoke-test in <=10 lines.
2. NO SILENT DATA LOSS. For every dataset and batch: bronze_rows = silver_upserted + quarantined + superseded_duplicates.
   Prove it with a query and store it in `recon_results`.
3. IDEMPOTENT. Re-running any batch or the whole job must not create duplicates or change results.
4. RAW EVIDENCE KEPT. Bronze is append-only with `_batch_id, _source_file, _ingested_at, _row_hash` and rescued data.
5. SQL/PYTHON COMPUTE ALL NUMBERS. The LLM only explains stored evidence. Never let it invent or calculate figures.
   Validate that every number in AI text exists in the evidence JSON.
6. SAFE ACTIONS. Anything that changes or deletes data needs an APPROVED row in `action_audit` and runs in
   DRY_RUN mode by default. Never run destructive commands (DROP, DELETE, TRUNCATE, bundle destroy) without asking the user.
7. CONFIG-DRIVEN. Rules and datasets live in `ctl_dataset_config` and `ctl_rule_catalog`, not in hard-coded notebook logic.
8. Catalog and schema come from bundle variables / job parameters only. Never hard-code them in notebooks.
9. Secrets: never print, log or commit tokens. Do not read `.env` or credential files.
10. Keep scope small. If a feature is not working after 15 minutes, cut it using the cut order in section 6.

## 4. Repo layout (bundle = Declarative Automation Bundles, formerly Asset Bundles)
```
databricks.yml            variables + targets (practice, hackathon)
resources/jobs.yml        job: tasks in order, retries on ingestion tasks
resources/*.yml           (later) dashboard, app
src/*.ipynb               notebooks (Python default, SQL cells start with %sql)
app/                      Streamlit operations app (Databricks App)
data/                     generated synthetic CSV/JSON (committed for submission)
docs/                     assumptions.md, feature_audit.md, decisions.md, test_evidence.md, architecture.md
submission/               demo_script.md, deck_outline.md
dev.ps1                   validate | deploy | run | destroy
```
Notebook order: 00_setup, 01_generate_data, 02_profile, 03_bronze_ingest, 04_silver_merge, 05_dq_reconcile,
06_exceptions_scoring, 07_ai_incident, 08_validation_trace.
Full design is in skill `pharma-migration-factory-spec`. Code style is in `notebook-style-and-validation`.

## 5. Working loop (every task)
1. State the plan in 3-5 lines. 2. Research needed features (skill 1). 3. Build the smallest slice.
4. Run it (`.\dev.ps1 validate`, `deploy`, `run`, or run the cell). 5. Check output with a count/assert query.
6. Append a line to `docs/test_evidence.md` (what was tested, result, timestamp). 7. Commit. Then next slice.
Never claim something works unless you ran it and saw the result. If blocked, say what failed and the exact error.

## 6. Priorities and cut order
Milestones: M1 happy path Bronze->Silver->Gold (by ~12:45). M2 rules+recon+run_log+exceptions (by ~1:15).
M3 scoring+AI explanation (by ~1:40). M4 dashboard+app (by ~2:10). M5 fault demo, video, README, zip (by ~3:00).
Cut order if late: Genie, IsolationForest, app (fallback: dashboard + notebook approval cell), transient-retry demo.
NEVER cut: quarantine invariant, reconciliation, idempotent re-run, record trace, test evidence.

## 7. Definition of done
- `./dev.ps1 run` reproduces the full workflow from scratch on an empty schema.
- Happy path run + one injected fault run, each with run_log, dq_results, recon_results, exceptions.
- Anomaly score explained with supporting metrics and a precision/recall table on labelled historical batches.
- AI incident summary stored with its evidence and a numbers-grounding check result.
- Dashboard, app (or fallback), record-trace query, README, architecture, test evidence, demo script.
