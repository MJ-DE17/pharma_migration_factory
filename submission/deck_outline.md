# Deck Outline — DE-058 Pharma Historical Data Migration Factory

## Slide 1: Title
- **DE-058: Historical Data Migration Factory (Pharmaceuticals)**
- Metadata-driven, zero-silent-loss lakehouse migration on Databricks Serverless + Responsible AI Ops Console

## Slide 2: Business Problem
- Legacy ERP product extracts and distributor sales feeds arrive with silent duplicates, schema drift, malformed fields, orphan references, stale overwrites, late deliveries, and legacy control-total mismatches.
- Manual spreadsheet triage misses revenue-at-risk records and risks non-compliant silent data loss in a regulated pharma environment.

## Slide 3: Architecture on Databricks
- Embed Mermaid diagram from `docs/architecture.md`.
- 4 governed Unity Catalog schemas (`pharma_migration`, `bronze`, `silver`, `gold`), 100% serverless Lakeflow Job, AI/BI Dashboard, Streamlit Databricks App.
- Config-driven via `ctl_dataset_config` and `ctl_rule_catalog` — adding a dataset/rule requires metadata, not rewritten pipelines.

## Slide 4: Data Engineering Rigor (Zero Silent Loss & Idempotency)
- Exact 5-term per-batch balance equation: `bronze_rows = inserted + updated + quarantined + superseded_dup + superseded_stale` (**10/10 batches balanced**).
- Totals verified vs independent pandas reference: Bronze `223 / 3,527`, Silver & Gold `148 / 3,439`, Quarantine `10 / 61` (`B006` skipped as F1).
- Re-run proof (I2): 2 full runs, **1 identical Gold fact hash**.
- Full lineage trace (I4): `E-B001-00001` followed across Bronze → Silver → Gold.

## Slide 5: Fault Handling Matrix (F1–F9)
- Summary table of all 9 planted faults (duplicate delivery F1, `channel` drift F2, stale/late F3, malformed values F4, orphan product_ids F5, 26h SLA breach F6, transient retry F7, control mismatches F8, in-batch duplicates F9) — all caught and classified deterministically.

## Slide 6: Anomaly Scoring & Evaluation
- Robust z-score `(x - median) / (1.4826 * MAD)` with one-sided error/lag scoring (clean batches score `< 17`, faulted batches `49.55–100.0`).
- Evaluated on 60 labelled historical batches: selected threshold `20.0` → **Precision 1.00, Recall 1.00, F1 1.00**.

## Slide 7: Responsible AI & Safe Operations
- SQL/Python compute all numbers; `system.ai.claude-sonnet-5-5` only explains structured evidence JSON (6 cached calls, well under $40 cap).
- Deterministic numbers-grounding validator (`I5`): **5 PASS** (verbatim numbers), **1 FAIL** caught honestly (`$15.97M` vs `15972777.93`).
- Least-privilege Databricks App (`pharma-migration-ops`): `MODIFY` **only** on `action_audit`, **DRY_RUN** approvals by default.

## Slide 8: Business Value & Next Steps
- **Value:** Audit-ready pharma migration with zero silent loss, prioritized value-at-risk triage (`$15.97M+` late batch & `$1.3M+` quarantined sales surfaced immediately), and rapid human-in-the-loop resolution.
- **Next steps:** Parameterize multi-source onboarding templates, add Slack/email alert hooks on `is_anomaly`, and promote bundle target to production CI/CD.
