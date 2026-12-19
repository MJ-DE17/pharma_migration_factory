---
name: submission-packager
description: Use in the last 60-90 minutes to produce the README, architecture view, test evidence, demo script, deck outline and the export zip before workspace access ends at 3:30 PM IST.
---

# Submission checklist (target: finished by 3:15 PM, access ends 3:30 PM IST)
Deliverables: (1) codebase + README + synthetic data, (2) demo video, (3) customer-facing deck. Zip name: `<Name>_DE-058.zip`.

## README must contain
Problem and approach; architecture diagram (mermaid or image); setup (CLI OAuth login, set variables, `.\dev.ps1 validate|deploy|run`);
how to reproduce the happy path and the fault run; assumptions and limitations; data dictionary (tables); invariants and results;
responsible-AI notes; known gaps; a table mapping each requirement in the problem statement to where it is implemented.

## Docs to finish
- `docs/architecture.md` (layers, control tables, flow of an exception from detection to approval)
- `docs/test_evidence.md` (every invariant result with timestamps; job run URLs or IDs)
- `docs/assumptions.md` (prices, thresholds, SLAs, model choices, synthetic data statement)
- `submission/demo_script.md` and `submission/deck_outline.md` (problem, architecture, business value on Databricks, what was demonstrated)

## Export before access ends
- Git commit everything; zip repo including `data/` CSV/JSON and generated notebooks (`databricks bundle` sources already local).
- Export any workspace-only artifacts: dashboard (export JSON or screenshots), app source, notebook outputs/screenshots, job run screenshots.
- Record demo clips as each milestone works (screen recorder), then stitch. Do not leave recording to the last 20 minutes.
- Confirm nothing in the zip contains tokens or real data.
