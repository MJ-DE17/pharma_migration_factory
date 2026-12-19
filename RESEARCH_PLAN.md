# RESEARCH_PLAN.md - 25-minute docs sprint for DE-058

Goal: replace guesses with verified, current Databricks syntax BEFORE building. Run these in parallel with the user doing
workspace login. For each item: read current docs, run a <=10-line smoke test, add a row to `docs/feature_audit.md`.
Stop an item after ~3 minutes; if it fails, use the fallback and log it in `docs/decisions.md`.

| # | Question to answer | Where to look | Smoke test | Fallback |
|---|---|---|---|---|
| R1 | Can we log in with OAuth, see catalog `manasadevi_j`, create schemas `pharma_migration`, `bronze`, `silver`, `gold` (`IF NOT EXISTS`) and volume `raw_data` in `pharma_migration`? | CLI auth docs | `databricks current-user me -p hackathonn`; `CREATE SCHEMA IF NOT EXISTS` (4 schemas) + `CREATE VOLUME IF NOT EXISTS`; prove with `SHOW SCHEMAS IN manasadevi_j` and `SHOW VOLUMES IN manasadevi_j.pharma_migration` | If any `CREATE SCHEMA` fails, report exact error and use single-schema fallback `pharma_migration` (log in `docs/decisions.md`); ask organiser only about permissions |
| R2 | Warehouse id for `manasadevi_j`; can we run SQL via the CLI/API? | SQL Statement Execution API docs | `SELECT current_user()` | Run SQL in notebooks only |
| R3 | Do bundle jobs accept `.ipynb` `notebook_path`, pass job parameters as widgets, and run on serverless without cluster config? | Bundle job resource docs/examples | Deploy a 2-cell notebook, run, print widgets | Use source-format `.py` notebooks |
| R4 | Incremental ingestion of CSV and JSON from a Volume: Auto Loader (`cloudFiles`, `availableNow`) vs `read_files` + batch manifest; schema evolution and rescued data options | Auto Loader docs (schema evolution modes) | Ingest 2 tiny files, add a column in file 2, confirm handling and `_rescued_data` | Manifest-driven `read_files` batch loads |
| R5 | Delta `MERGE` for upsert keeping latest `change_ts`, plus dedupe pattern; is `AUTO CDC` worth it? | Delta MERGE docs; Lakeflow AUTO CDC docs | MERGE with older and newer rows for the same key | Plain MERGE (default decision) |
| R6 | Lakeflow Jobs retry settings and repair runs in bundle YAML | Jobs task settings docs | Force a failure once, confirm retry | Python retry loop with logging |
| R7 | `ai_query`: exact signature, model name `system.ai.claude-sonnet-5-5`, structured output option, error handling, cost behaviour | AI Functions docs | 3 rows only | `ai_summarize`/`ai_classify` or skip AI text and show evidence only |
| R8 | Table features worth using for audit/trace: CHECK constraints, informational PK, Change Data Feed, Unity Catalog lineage | Delta/UC docs | Create a table with a CHECK and violate it | Rule catalog + quarantine only |
| R9 | AI/BI dashboards: can they be created from SQL datasets in this workspace and exported/deployed with the bundle? | AI/BI dashboard docs, bundle dashboard resource | Create 1 chart from `dq_results` | Build in UI, export JSON/screenshots |
| R10 | Databricks Apps: Streamlit template, how the app authenticates to the SQL warehouse, permissions, deploy via bundle or CLI | Databricks Apps docs | Hello-world app reading 5 rows | Dashboard + notebook approval cell |
| R11 | Structured logging and run IDs: how to get job run id / task values inside a notebook | Jobs parameters and task values docs | Print run id in a job run | Generate own UUID per run |
| R12 | (Optional) Genie / MCP in Antigravity | Antigravity MCP docs, Databricks MCP docs | Only if time remains | Skip |

## Decisions to record after research (docs/decisions.md)
1. Ingestion approach (Auto Loader vs manifest `read_files`).  2. MERGE vs AUTO CDC.  3. App vs fallback.  4. `.ipynb` vs `.py` notebooks.
5. Which ai_query options worked and the per-call cost observed.

## Output of the sprint
`docs/feature_audit.md` fully filled for R1-R11, a short "what changed from my assumptions" note, and then start milestone M1.
