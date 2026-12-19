---
name: debug-job-run
description: Use when a Databricks job run fails on dev or returns unexpected output/counts.
---

# Debug Job Run

1. Fetch the run details and task error output:
   - `databricks jobs get-run <run_id> -p <profile>`
   - `databricks jobs get-run-output <task_run_id> -p <profile>`
2. Classify the failure:
   - **Code / data logic** (schema mismatch, null, KeyError, duplicate)
   - **Config / bundle** (missing param, wrong entry point, wheel path)
   - **Auth / permissions / secret** (missing scope, ACL, expired profile)
   - **Infra / transient** (timeout, serverless cold start)
3. Reproduce logic failures locally with a failing unit test in `hackathon/tests/unit/`.
4. Fix the root cause cleanly. **Never** fix by hardcoding values, disabling checks, or granting broad permissions.
5. Re-run `make check`, redeploy to `dev` (`make deploy`), and re-run (`make run`).
6. Report the root cause, the fix, the regression test added, and verified run status.
