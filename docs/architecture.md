# Architecture — DE-058 Historical Data Migration Factory (Pharmaceuticals)

## 1. Medallion Lakehouse Overview

```mermaid
flowchart LR
    subgraph Vol["UC Volume: manasadevi_j.pharma_migration.raw_data"]
        L1["landing/erp/products/B001..B005/*.csv"]
        L2["landing/distributor/sales_events/B001..B006/*.jsonl"]
        C1["control/*.csv (config, rules, totals, schedule, history, faults)"]
    end

    subgraph Bronze["Schema: manasadevi_j.bronze (append-only, raw strings + _rescued_data)"]
        BP["bronze_products (223 rows)"]
        BS["bronze_sales_events (3,527 rows; B006 skipped as F1)"]
    end

    subgraph Silver["Schema: manasadevi_j.silver (typed, deduped, latest-wins MERGE)"]
        SP["silver_products (148 rows)"]
        SS["silver_sales_events (3,439 rows)"]
        QR["quarantine_records (10 prod + 61 sales)"]
    end

    subgraph Gold["Schema: manasadevi_j.gold"]
        GDP["gold_dim_product (148 rows)"]
        GFS["gold_fact_sales (3,439 rows)"]
        V1["gold_pipeline_health (view)"]
        V2["gold_business_impact (view)"]
    end

    subgraph Ops["Schema: manasadevi_j.pharma_migration (control & observability)"]
        CTL["ctl_dataset_config, ctl_rule_catalog, ctl_batch_manifest"]
        LOG["run_log, dq_results, recon_results, recon_control"]
        AI["anomaly_scores, scoring_eval, exceptions, action_audit, validation_results"]
    end

    L1 --> BP
    L2 --> BS
    C1 --> CTL
    BP --> SP
    BS --> SS
    BP --> QR
    BS --> QR
    SP --> GDP
    SS --> GFS
    GDP --> GFS
    CTL --> V1
    LOG --> V1
    GFS --> V2
```

## 2. Exception Lifecycle (Detection → Grounded AI → Human Approval)

```mermaid
flowchart TD
    A["Fault detected (F1-F9) by deterministic rules"] --> B["SQL computes affected_records, value_at_risk_usd, evidence JSON"]
    B --> C["07_exceptions_scoring: robust z-score vs batch_history (one-sided error/lag)"]
    C --> D["priority = risk_score * max(value_at_risk_usd, 1) * criticality_weight"]
    D --> E["08_ai_incident: ai_query(claude-sonnet-5-5) cached by evidence_hash"]
    E --> F["Deterministic numbers-grounding check (I5): PASS or FAIL"]
    F --> G["action_audit row created as PENDING + DRY_RUN"]
    G --> H["Streamlit App (pharma-migration-ops): Human reviews evidence + AI badge"]
    H --> I["Approve (DRY_RUN) or Reject -> writes audit trail only (no destructive mutations)"]
```

## 3. Pipeline Orchestration (`resources/jobs.yml`, serverless)
1. `00_setup` — schemas, volume, Delta DDL, `T(layer, table)` resolver
2. `01_load_data` — verifies landed files (no regeneration) & seeds control tables
3. `02_profile` — profiles files & flags schema drift (`SCH_001` / F2)
4. `03_bronze_ingest` — SHA-256 manifest, skips `B006` (F1), retry loop (F7), appends raw rows + `_rescued_data`
5. `04_silver_merge` — in-batch dedupe (`superseded_dup`), rule evaluation in `rule_id` order (`quarantine_records`), latest-wins Delta `MERGE` (`inserted`, `updated`, `superseded_stale`), 5-term balance in `recon_results`
6. `05_gold_build` — `gold_dim_product`, `gold_fact_sales`, `gold_pipeline_health`, `gold_business_impact`
7. `06_dq_reconcile` — legacy control totals (`recon_control` / F8), freshness (`FRS_001` / F6), drift (`SCH_001` / F2), deterministic `exceptions`
8. `07_exceptions_scoring` — robust z-score scoring, P/R/F1 evaluation (`scoring_eval`), `exceptions.priority`, `action_audit` (`PENDING`/`DRY_RUN`)
9. `08_ai_incident` — `ai_query('system.ai.claude-sonnet-5-5')` (cached, capped), numbers-grounding check (`PASS`/`FAIL`)
10. `09_validation_trace` — asserts invariants `I1`–`I5` into `validation_results`

## 4. Security & Governance
- **No PATs:** OAuth U2M via Databricks CLI (`-p hackathonn`) for dev/deploy; OAuth M2M via SDK `Config` for the Streamlit app.
- **Least-privilege App SP (`b1913efe-7bb3-4f81-bcfa-4e03a8a366e4`):** `USE_CATALOG` on `manasadevi_j`, `USE_SCHEMA`+`SELECT` across all 4 schemas, `MODIFY` **only** on `manasadevi_j.pharma_migration.action_audit`.
- **Parameterized 3-part names:** All notebooks read `catalog`, `control_schema`, `bronze_schema`, `silver_schema`, `gold_schema`, `volume_root` as job parameters / widgets; zero hard-coded schemas or `USE SCHEMA`.
