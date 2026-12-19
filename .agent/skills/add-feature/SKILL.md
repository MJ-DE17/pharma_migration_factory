---
name: add-feature
description: Use when adding, changing, or extending any feature or business rule in dbx_project.
---

# Add Feature

1. Restate the feature, input/output tables, and acceptance criteria in 2–3 lines.
2. Stop and ask the user if the change requires `prod`, new credentials, or a new dependency.
3. Write a failing unit test first under `hackathon/tests/unit/`.
4. Implement the pure PySpark DataFrame transformation in `hackathon/src/dbx_project/<layer>/transforms.py` (no I/O, typed, uses logger if needed; check current Databricks docs/GA status before adopting CDC/Auto Loader/new features).
5. Wire I/O only in `hackathon/src/dbx_project/<layer>/<layer>.ipynb` (Markdown + PySpark cells, `cfg.table(name)`, idempotent `MERGE`/CDC or `overwrite`, Volume ingestion where applicable, and a `spark.sql(...)` check cell — no `%sql` magic so `ruff` stays clean).
6. Thread any new config parameter through `hackathon/databricks.yml`, `hackathon/resources/jobs.yml` (`base_parameters`), and `common/config.py`.
7. Run `uv build --wheel` and `make check` (`lint`, `test`, `validate`). Fix failures without weakening tests.
8. Deploy to `dev` (`make deploy`), run the job (`make run`), and run integration tests (`make integration`) + data-level cross-verification (row counts, nulls, dupes, schema, KPI tie-outs).
9. Scan `git diff` for secrets, tokens, or hardcoded environment values.
10. Report files changed, commands run, pass/fail status, and anything NOT verified.
