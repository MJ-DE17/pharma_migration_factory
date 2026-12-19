---
name: deploy-env
description: Use when deploying the bundle or triggering jobs in dev (and explaining prod steps to a human).
---

# Deploy Environment

## Dev (Agent or Human)
1. Confirm `make check` (`lint`, `test`, `validate`) passed.
2. Confirm target is `dev` — **never** pass `-t prod`, `--force`, or `--auto-approve`.
3. Run `make deploy` (`databricks bundle deploy -t dev`).
4. Run `make run` (`databricks bundle run medallion_job -t dev`).
5. Run `make integration` against deployed `dev` tables.
6. Report the job run URL/status and any failures.

## Prod (Human ONLY)
1. Agent **stops** and asks the human to execute prod deployment.
2. Human verifies `dev` passed end-to-end and reviews `git diff`.
3. Human replaces any `REPLACE_` placeholders in `hackathon/databricks.yml` (secret scope, workspace host, `run_as`).
4. Human runs:
   - `databricks bundle validate -t prod -p <profile>`
   - `databricks bundle deploy -t prod -p <profile>`
   - `databricks bundle run medallion_job -t prod -p <profile>`
