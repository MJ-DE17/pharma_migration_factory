---
name: databricks-docs-first
description: Use BEFORE using any Databricks feature, SQL function, CLI command, bundle key or product name. Forces current-docs research, a smoke test, and an entry in docs/feature_audit.md, because model memory of Databricks is outdated.
---

# Databricks docs-first protocol

Databricks renames and replaces features often. Your training data is stale. Do not code from memory.

## Procedure (for each feature, max ~3 minutes)
1. Search the official docs (docs.databricks.com, English, AWS edition) for the feature. If you have browsing or a docs MCP, use it.
2. Note: current name, GA/Public Preview/Beta, the minimal working example, and any admin enablement needed.
3. Smoke-test in <=10 lines (one cell, tiny data). If it errors, read the error and the docs again; do not guess variants more than twice.
4. Append a row to `docs/feature_audit.md`:
   `| requirement | current feature | legacy to avoid | GA/Preview/Beta | doc URL | smoke test result |`
5. Put the doc URL in a code comment where the feature is used.
6. If a feature is Beta/Preview and not enabled in this workspace, use the fallback listed below and log it in `docs/decisions.md`.

## Names verified in current docs (Dec 2026)
- Databricks Asset Bundles are now "Declarative Automation Bundles" (CLI is still `databricks bundle ...`).
- System schema `system.lakeflow` (formerly `workflow`).
- "Vector Search" appears as "AI Search"; Genie "space ID" is now "Genie Agent ID".
- The community "AI Dev Kit" skills are deprecated in favour of official `databricks aitools` skills.

## Features to RESEARCH before use (not yet verified; do not assume)
Auto Loader options (schema evolution/rescue), `read_files`, Delta MERGE patterns, `AUTO CDC`, Lakeflow declarative pipeline
syntax, Lakeflow Jobs retry/repair keys in bundles, `ai_query` arguments and structured output, AI/BI dashboard
creation/deploy, Databricks Apps (Streamlit template, auth, SQL warehouse access), job parameters reaching notebook widgets,
`notebook_path` with `.ipynb` in bundles.

## Default decisions (change only with evidence)
- Ingestion: Auto Loader with `availableNow` trigger OR `read_files` batch driven by a batch manifest, whichever smoke-tests first.
- Upserts: plain Delta `MERGE` (full control) rather than `AUTO CDC`.
- Quality: our own rule catalog + results tables (not only pipeline expectations), so evidence is queryable.
- Orchestration: Lakeflow Job via bundle, serverless, retries on ingestion tasks.
