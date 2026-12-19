---
name: manage-secrets
description: Use when adding, reading, referencing, rotating, or auditing secrets, tokens, or credentials.
---

# Manage Secrets

1. **Human creates scope & secrets** (never commit values):
   - `databricks secrets create-scope <scope>`
   - `databricks secrets put-secret <scope> <key>` (interactive prompt, avoid echoing in shell history)
2. **Code reads secrets** only through `dbx_project.common.secrets.get_secret(scope, key)`:
   - In Databricks runtime: reads via `dbutils.secrets.get(scope, key)`.
   - Locally: reads uppercase env var `<KEY>` from environment / gitignored `.env`.
3. **YAML references secrets** only with Databricks syntax: `{{secrets/<scope>/<key>}}` — never literal values.
4. **Never print, log, or assert raw secret values** in code, tests, or chat output.
5. **Pre-commit secret scan** on staged changes:
   - `git diff --cached | grep -iE "(dapi[a-z0-9]{10,}|password\s*=|secret\s*=|token\s*=|api[_-]?key)"`
6. **If a secret leaks:** stop immediately, tell the user, **rotate/revoke** the secret in Databricks first, then remove it from git history.
