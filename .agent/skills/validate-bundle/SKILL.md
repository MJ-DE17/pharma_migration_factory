---
name: validate-bundle
description: Use after editing databricks.yml, resources/*.yml, or pyproject.toml before deploying.
---

# Validate Bundle

1. Run `make validate` (executes `scripts/validate.sh dev`, which runs `databricks bundle validate -t dev`).
2. Inspect the resolved output with `databricks bundle validate -t dev -o json` when changing variables or task paths.
3. Verify the checklist:
   - No literal secrets, tokens, or passwords in any YAML file.
   - Every variable (`catalog`, `schema`, `secret_scope`) is defined for both `dev` and `prod`.
   - `prod` specifies both `run_as` and `workspace.root_path`.
   - Every task `depends_on` and file/wheel path resolves cleanly.
4. Common errors and fixes:
   - *Multiple profiles matched:* set `DATABRICKS_CONFIG_PROFILE` or pass `-p <profile>`.
   - *Unknown variable:* declare under root `variables:` and set per target.
   - *Invalid wheel or notebook path:* confirm `[tool.hatch.build.targets.wheel]` (`packages = ["src/dbx_project"]`) in `hackathon/pyproject.toml`, run `uv build --wheel`, and verify `notebook_path` in `hackathon/resources/jobs.yml`.
5. Never bypass validation errors with `--force`.
