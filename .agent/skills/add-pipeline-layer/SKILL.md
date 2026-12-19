---
name: add-pipeline-layer
description: Use when adding a new table or task to the bronze, silver, or gold medallion layer.
---

# Add Pipeline Layer

1. Follow layer rules:
   - **Bronze:** raw schema + `_ingested_at` + `_source`.
   - **Silver:** cleaned, cast to explicit types, deduplicated, nulls handled.
   - **Gold:** business aggregates only (no raw row dumps).
2. Add a pure PySpark transform function in `hackathon/src/dbx_project/<layer>/transforms.py`.
3. Write unit tests in `hackathon/tests/unit/` covering: happy path, null values, duplicate rows, and an empty DataFrame.
4. Wire reads/writes in `hackathon/src/dbx_project/<layer>/<layer>.ipynb`:
   - Markdown header (`Purpose` / `Input` / `Output`) + one clear step per cell.
   - `from databricks.sdk.runtime import dbutils, spark` (sorted imports).
   - Read `catalog`, `schema`, `secret_scope` via `dbutils.widgets` into `AppConfig`.
   - Use `cfg.table(name)` and idempotent writes (`overwrite` or `MERGE` / CDC).
   - Finish with a pure-Python check cell (`spark.sql(f"... {target}").show()`, no `%sql` magic so `ruff` stays clean) validating row counts, nulls/dupes, and reconciliation.
5. Add the task to `hackathon/resources/jobs.yml` with explicit `depends_on`, `notebook_task` (`notebook_path` + `base_parameters`), and serverless `environment_key: default` (`../dist/*.whl`).
6. Rebuild wheel (`uv build --wheel`), run `make check`, then deploy/run/verify integration + data-level checks on `dev`.
