---
name: run-tests
description: Use whenever verifying code changes, debugging failures, or deciding which tests to run.
---

# Run Tests

1. Pick tests based on the change:

| Change | Tests to run |
| :--- | :--- |
| `transforms.py`, `common/` | `make test` (`pytest tests/unit`) |
| `<layer>.ipynb`, `jobs.yml`, `databricks.yml` | `uv build --wheel`, `make check`, then `make deploy && make run && make integration` |
| Docs / comments only | `make lint` |

2. Run `make lint` before tests to catch syntax/style/import issues fast (including `.ipynb` cells under `src/dbx_project/`).
3. On Windows, `hackathon/tests/conftest.py` sets `PYSPARK_PYTHON`/`PYSPARK_DRIVER_PYTHON` to `sys.executable`; run from `hackathon/` via `uv run pytest tests/unit -v`.
4. **Never weaken, delete, or skip a test to make it pass.** Fix the code or ask the user if the requirement changed.
5. Integration tests require these env vars pointing at the exact `targets.dev.variables` deployed from `hackathon/databricks.yml`:
   - `DBX_CATALOG`
   - `DBX_SCHEMA`
   - `DATABRICKS_HOST` (or active CLI profile via `DATABRICKS_CONFIG_PROFILE`)
6. Include data-level cross-verification checks (row counts, null keys, duplicate keys, schema, KPI tie-outs) after running the job.
7. Report exact pass/fail counts and explicitly state if Java/PySpark or workspace access prevented any test from running.
