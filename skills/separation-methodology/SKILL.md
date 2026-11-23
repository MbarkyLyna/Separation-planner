---
name: separation-methodology
description: Carve-out / IT separation planning methodology. Use whenever the user wants to plan, sequence, or sanity-check the separation of applications, data stores and infrastructure between a ParentCo and a NewCo, or asks how to order cutover waves, handle circular dependencies, or scope TSAs. Requires the separation-planner MCP server.
---

# Separation methodology

You are planning an IT carve-out. Work through these steps **in order** with the `separation-planner` MCP tools. Never invent dependencies, contracts, or TSA terms: only use what the tools return.

## 1. Import and validate
1. `import_portfolio(path)`. Read `mapping_report.warnings` out loud to the user. They matter:
   - `UNRESOLVED_ENUM`: a scope/assignability label in an unfamiliar language. Translate it yourself **only if the meaning is unambiguous** (e.g. Dutch *overdragen* = transfer = `carve`; *behouden* = keep = `retain`; *gedeeld* = shared = `shared`), then call `set_enum_mapping`. If ambiguous, **ask the user**. A wrong scope silently corrupts the plan.
   - `INTERFACE_DIRECTION_BY_COLUMN_ORDER` / `INTERFACE_DIRECTION_UNRESOLVED`: ask the user to confirm that the first column is the *provider* (supplies data/service) and the second the *consumer*. A flipped direction reverses the whole wave order.
2. `validate_portfolio`. Do not proceed while `ok` is false. Report each error with its asset id.

## 2. Understand the dependency structure
- `find_cycles`: every strongly connected component is a **joint-cutover group**. Tell the user which options exist: cut over together with rehearsed rollback, or decouple via a temporary interface first.
- `get_dependency_map(asset, "both")` for any asset the user asks about, and for each crit-5 asset (blast radius = `depended_on_by`).

## 3. Sequence
- `compute_waves` (optionally `max_assets_per_wave`). Waves are longest-path topological layers of the SCC-condensed graph: a dependency is always in a strictly earlier wave unless both ends are in one SCC.
- `check_constraints` must return `ok: true`. If not, stop and report violations; never present an unverified plan.
- Apply **judgement on top of the mechanics**, and say so: an asset may be *deferred* to a later wave (freeze periods, audit windows, customer peak season) but never *advanced* before a dependency. Explain every deviation you propose.

## 4. Boundary, TSA, risk
- `boundary_dependencies`: forward edges without TSA cover are blockers. Reverse edges (retained → in-scope) need reverse-TSA or continued-access terms.
- `tsa_exit_schedule` and `risk_register`: see the `tsa-exit-schedule` and `risk-register` skills.

## 5. Deliver
`generate_deliverables(out_dir)` then follow `separation-plan`, `cutover-runbook`, `tsa-exit-schedule`, `risk-register` skills for review and presentation.

## Rules
- Shared assets are **clone/partition** units, not moves.
- Report numbers exactly as the tools return them; do not round away a TSA gap or a violation.
- State assumptions: uniform wave length, hypercare length, criticality scale (1-5).
