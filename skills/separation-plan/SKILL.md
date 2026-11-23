---
name: separation-plan
description: Generate and review the IT separation plan (wave plan, circular-dependency clusters, constraint verification, boundary dependencies) for a carve-out. Use when the user asks for the separation plan, wave plan, or "what moves when". Requires the separation-planner MCP server and the separation-methodology skill.
---

# Separation plan

1. Ensure the methodology steps 1-3 are done (`import_portfolio`, `validate_portfolio`, `compute_waves`, `check_constraints` = ok).
2. `generate_deliverables(out_dir, title)` renders `separation_plan.md` from `templates/separation_plan.md` (the single source of truth for the structure; edit the template to change house style).
3. Read the generated file and **review it before presenting**:
   - Executive summary numbers must equal the tool output (waves, clusters, uncovered boundary deps).
   - Section 5 must state 0 violations. If not, do not present.
   - Check that every joint-cutover cluster is called out with the decouple-or-cutover-together options.
4. Present a 5-line summary to the user, then link the file. Lead with the decisions they must make (clusters, uncovered boundary dependencies, deferrals), not with the table.

Template placeholders: `$title $generated $version $start $wave_weeks $summary $method $waves_table $mermaid $sccs $constraints $boundary $assumptions`.
