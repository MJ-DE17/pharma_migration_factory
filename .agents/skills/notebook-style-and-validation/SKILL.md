---
name: notebook-style-and-validation
description: Code style, notebook structure, logging, idempotency patterns and test-evidence rules for every notebook, SQL cell and job in this project. Use when writing or reviewing any code.
---

# Style (readable by a junior, reviewable by an AI agent)
- Notebooks are `.ipynb`, Python default. SQL cells start with `%sql`. One step per cell, labelled `# Step N: ...`.
- First cell: markdown header with Purpose, Input tables, Output tables. Step 0 reads widgets `catalog`, `control_schema`, `bronze_schema`, `silver_schema`, `gold_schema`. Never rely on `USE SCHEMA`; always use fully qualified three-part names via helper `T(layer, table)` from `00_setup` inside `spark.sql(f"""...""")`.
- Comment WHY, not what. Descriptive names (`quarantined_rows`, not `qr`). No giant chained one-liners.
- Last cell of each notebook: a check cell showing row counts and any assertion results.
- Helper code shared by notebooks goes in one `src/common` notebook or Python module; avoid copy-paste. Check how `%run`/imports behave in the bundle job first.
- Writes are idempotent: `CREATE OR REPLACE`, `MERGE`, or `INSERT ... WHERE NOT EXISTS`. Tag every write with `batch_id`.
- Structured logging: write to `run_log` (run_id, batch_id, step, level, message, attempt, ts, details JSON). Wrap each step in try/except; log, then re-raise unless the failure is a handled quarantine.
- Retries: only for TRANSIENT errors, exponential backoff (e.g. 3 tries), each attempt logged. Never retry data-quality failures.
- Errors must name the dataset, batch and rule. Never swallow exceptions.

# Validation
- After building each slice, run it and verify with a count/assert query. Never say "works" without evidence.
- Append to `docs/test_evidence.md`: `| time | what was tested | query/command | result |`.
- Required tests: I1-I5 from the design skill, schema-drift handled, malformed rows quarantined, duplicate batch skipped, retry succeeded, AI grounding check.
- Use tiny data while developing (3 rows for AI calls, small batches for pipelines).
- Commit after each working slice with a clear message.

# Pitfalls to avoid
- Hard-coding catalog/schema/paths. Using stale feature names. Printing secrets. Dropping rows without a quarantine record.
- Letting an LLM compute numbers. Building features not in the spec before the happy path works.
