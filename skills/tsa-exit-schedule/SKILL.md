---
name: tsa-exit-schedule
description: Produce and interpret the TSA (Transitional Service Agreement) exit schedule: planned exit dates from the wave plan vs. contractual TSA terms, extension gaps and overhang savings. Use when the user asks about TSA exit, TSA duration, TSA cost or TSA extension. Requires the separation-planner MCP server.
---

# TSA exit schedule

1. `tsa_exit_schedule` (JSON) or `generate_deliverables` (`tsa_exit_schedule.md/.csv` from `templates/tsa_exit_schedule.md`).
2. Exit date = cutover date of the **last** wave containing a supported in-scope asset + hypercare (default 4 weeks). Day 1 and wave length are parameters on `compute_waves` (`start`, `wave_weeks`); always state them.
3. Status meanings: `GAP_EXTENSION_NEEDED` (negotiate an extension; cost shown) · `OVERHANG_SHORTEN_TERM` (term > 3 months beyond exit; negotiate early termination) · `NO_IN_SCOPE_ASSETS` (check the supports list).
4. Recommend per gap: extend the TSA **or** pull the supported waves forward. Name which waves and what that would break (use `get_dependency_map`).
5. Never present cost impact as a forecast: it is `months × monthly cost` from the imported records.
