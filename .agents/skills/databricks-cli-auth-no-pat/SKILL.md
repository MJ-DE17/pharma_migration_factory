---
name: databricks-cli-auth-no-pat
description: Use for connecting to the Databricks workspace, running SQL, deploying the bundle, or when a personal access token (PAT) is mentioned. There is NO PAT; authenticate with OAuth through the Databricks CLI.
---

# Connecting without a PAT

The participant has no personal access token. Never ask for one, never generate one, never paste tokens into files.

## One-time login (user does this in a terminal; a browser opens for Diggibyte SSO)
```powershell
databricks auth login --host https://diggibyte.databricks.com --profile hackathonn
databricks auth profiles
databricks current-user me -p hackathonn
```
If login fails, retry with `--host https://dbc-a1adf718-02a7.cloud.databricks.com`.
OAuth tokens are cached by the CLI and refreshed automatically. Nothing secret lives in the repo.

## Everyday commands (always pass `-p hackathonn`; bundle target stays `hackathon`)
```powershell
databricks warehouses list -p hackathonn              # find the warehouse id for "manasadevi_j"
databricks bundle validate -t hackathon -p hackathonn
databricks bundle deploy   -t hackathon -p hackathonn
databricks bundle run <migration_job_key> -t hackathon -p hackathonn
```
Use `.\dev.ps1 validate|deploy|run|destroy` which wraps these (defaults to target `hackathon` and profile `hackathonn` without reading `.env`).

## Running ad-hoc SQL from the terminal
Use the Statement Execution API through the CLI (research exact flags in docs first; log in feature_audit):
```powershell
databricks api post /api/2.0/sql/statements -p hackathonn --json '{"warehouse_id":"<ID>","statement":"SELECT current_user()","wait_timeout":"30s"}'
```
Alternatively run SQL inside notebooks deployed by the bundle. Prefer the bundle job for anything repeatable.

## MCP (optional, 5-minute time box)
Antigravity MCP config: Agent pane, `...` menu, MCP Servers, Manage MCP Servers, View raw config
(`~/.gemini/antigravity/mcp_config.json`). Entries use `serverUrl`. Managed Databricks MCP endpoints
(research current URL; format seen in docs: `https://<host>/ai-gateway/mcp-services/system.ai.dbsql`) normally need OAuth or a token.
If Antigravity cannot complete the auth, STOP and use the CLI path above. Do not burn time on MCP.

## Models from outside the workspace
Not needed. Model calls happen INSIDE the workspace with `ai_query(...)` using `system.ai.<model>` names.
The external AI gateway address needs a PAT with the ai-gateway scope; skip it.

## Safety
Do not read `.env`, `~/.databrickscfg` or any credential file. Ask before any command that deletes or overwrites workspace data.
