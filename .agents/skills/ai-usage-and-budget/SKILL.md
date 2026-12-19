---
name: ai-usage-and-budget
description: Rules for calling Databricks-hosted models, AI functions and Genie inside the solution within the 40 USD budget, with grounding and responsible-AI checks. Use before any ai_query/ai_* call.
---

# Budget (40 USD per person, hard stop)
- Default model `system.ai.claude-sonnet-5-5` for incident summaries. `system.ai.claude-haiku-5-5` for cheap classification/extraction.
  Avoid Opus 5.5 and GPT-6.x unless nothing else works.
- Test every prompt on 3 rows first. Cap at ~25 model calls per run. Cache results by `evidence_hash` in `exceptions`; never re-call for unchanged evidence.
- Keep prompts short: send the structured evidence JSON, not raw tables. Limit output (~150 words).
- Genie: skip unless everything else is done; use once for a demo question at most.
- Log each call (model, tokens if available, prompt_version) in `run_log`. Stop AI calls if an error says budget/limit reached; the solution must still work without AI (show evidence only).
- Use the IDE's own model (Antigravity) for coding help; keep the workspace budget for in-solution AI.

# Grounding and responsible AI
- The LLM explains; code decides. Exception type, priority, and recommended action come from deterministic rules/scores.
- Prompt template: "You are a data-operations assistant. Use ONLY the JSON evidence below. Do not invent numbers or causes. If evidence is insufficient, say so. Return JSON: summary, likely_cause, next_action."
- After generation: check every number in the output exists in the evidence; store `grounding_check` PASS/FAIL; show FAIL results as unverified.
- Never send real personal or confidential data (all data is synthetic anyway). Never auto-execute AI-suggested actions; they go to `action_audit` as PENDING.
- Document model, prompt version, limitations in `docs/assumptions.md`.
- Verify `ai_query` syntax in current docs before first use (skill: databricks-docs-first).
