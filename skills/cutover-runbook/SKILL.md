---
name: cutover-runbook
description: Draft the cutover runbook (per-wave prerequisites, T-minus timeline, per-asset cutover steps, rollback) from the computed separation waves. Use when the user asks for a runbook, cutover plan, or go-live checklist. Requires the separation-planner MCP server.
---

# Cutover runbook (draft)

1. `generate_deliverables` writes `cutover_runbook_draft.md` from `templates/cutover_runbook.md`. Step lists per asset kind (infrastructure / datastore / application) live in `src/separation_planner/reports.py::STEPS`: tailor them to the client.
2. The output is a **draft**: every step needs an owner, duration, and validation by the asset owner. Say this explicitly.
3. Add what the model cannot know: change-freeze calendars, hypercare staffing, business-owner names, test evidence. Ask the user for these; do not invent them.
4. Verify each wave's `Prerequisites` line names only assets from earlier waves, and that joint-cutover groups are shown as unsplittable.
5. Critical (crit 5) assets: confirm a rollback rehearsal is planned before the wave.
