---
name: risk-register
description: Generate and review the separation risk register (circular dependencies, vendor consent, vendor notice windows already too late for the planned cutover, TSA gaps, single points of failure, shared regulated data, end-of-life) with likelihood x impact scoring. Use when the user asks for risks, a risk register, or "what could go wrong". Requires the separation-planner MCP server.
---

# Risk register

1. `risk_register(limit)` for the top risks and per-asset aggregation; `generate_deliverables` writes `risk_register.md/.csv` from `templates/risk_register.md`.
2. Scoring is rule-based and transparent: score = likelihood x impact (1-5 each); Critical >= 20, High >= 12, Medium >= 6. Rules are in `src/separation_planner/planning.py::risk_register`.
3. **Review like a practitioner.** The rules know nothing about plant-floor realities, regulatory deadlines, or people risk. In the evaluation, the engine ranked the MES (crit 5, OT) below the reference because no rule fires on OT criticality. Ask the user for such risks and add them with an owner.
4. Present the top 5 with the *decision* each needs (consent to chase, TSA to extend, cluster to decouple), not the whole table.
5. Owners are `TBD` by design; assign them with the user.
