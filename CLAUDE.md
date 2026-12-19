# Project context
Solo hackathon, Data Engineering. Databricks, Unity Catalog, serverless.
Problem: TODO (paste tomorrow).
Deploy with Declarative Automation Bundles (formerly Asset Bundles): databricks.yml + resources/*.yml, notebooks in src/.
Catalog and schema come ONLY from bundle variables / job parameters. Never hard-code them.

## Rules
1. Docs first: check the relevant skill or docs.databricks.com before using any feature.
   Use current names. State GA/Preview/Beta. Put the doc URL in a comment. If unsure, say so.
2. Smoke-test a feature in 10 lines before building on it.
3. SQL computes all numbers; the LLM only explains them. Validate LLM output.
4. Junior-readable code: header cell (Purpose/Input/Output), one step per cell ("Step N"),
   comment the why, descriptive names, a check cell with row counts at the end.
5. Idempotent writes (CREATE OR REPLACE / MERGE). Re-running must be safe.
6. Never print or commit secrets. Log assumptions in docs/assumptions.md.
7. After any change: validate with `scripts/validate.sh dev` (or `databricks bundle validate -t dev` in `hackathon/`), then deploy, then run.
