---
name: separation-methodology
description: Carve-out / IT separation planning methodology. Use whenever the user wants to plan, sequence, or sanity-check the separation of applications, data stores and infrastructure between a ParentCo and a NewCo, or asks how to order cutover waves, handle circular dependencies, or scope TSAs. Requires the separation-planner MCP server.
---

# Separation methodology

You are planning an IT carve-out. Work through these steps **in order** with the `separation-planner` MCP tools. Never invent dependencies, contracts, or TSA terms: only use what the tools return.

## 1. Import and validate
0. **Provenance first.** `import_portfolio` returns `provenance`. If it is not `real`, say so up front: every deliverable is stamped DEMO/SYNTHETIC/UNSPECIFIED and must not be presented as a client plan.
1. `import_portfolio(path)`. Read `mapping_report.warnings` out loud to the user. **Planning is blocked** (`compute_waves` and everything after it fails) while any blocking warning is open. Resolve it, or get the USER's explicit confirmation and then call `acknowledge_warnings(codes)`. Never acknowledge on your own initiative. They matter:
   - `UNRESOLVED_ENUM`: a scope/assignability label in an unfamiliar language. Translate it yourself **only if the meaning is unambiguous** (e.g. Dutch *overdragen* = transfer = `carve`; *behouden* = keep = `retain`; *gedeeld* = shared = `shared`), then call `set_enum_mapping`. If ambiguous, **ask the user**. A wrong scope silently corrupts the plan.
   - `UNPARSEABLE_NUMBER`: a cost/notice value was ambiguous (e.g. `2.400` could be 2.4 or 2,400) and was NOT read; ask the user for the intended value or fix the source file. `REJECTED_ROW`, `UNASSIGNED_FILE`, `MISSING_REQUIRED_COLUMNS`: report them; the source data needs fixing.
   - Unresolved enum labels (`mapping_report.unresolved`): first try `resolve_enum_labels_with_llm` (sends only the column header and the labels). Show the user every accepted mapping and its rationale; after the USER confirms, `acknowledge_warnings(["LLM_RESOLVED_ENUM"])`. Labels it marks `needs_human` go to the user and `set_enum_mapping`.
   - `LOW_CONFIDENCE_MAPPING` / `TABLE_TYPED_BY_CONTENT`: show the user each mapped column (`mapping_report.columns`) and ask them to confirm.
   - `INTERFACE_DIRECTION_BY_COLUMN_ORDER` / `INTERFACE_DIRECTION_UNRESOLVED`: ask the user to confirm that the first column is the *provider* (supplies data/service) and the second the *consumer*. A flipped direction reverses the whole wave order.
2. `validate_portfolio`. Do not proceed while `ok` is false. Report each error with its asset id.

## 2. Understand the dependency structure
- `find_cycles`: every strongly connected component is a **joint-cutover group**. Tell the user which options exist: cut over together with rehearsed rollback, or decouple via a temporary interface first.
- `get_dependency_map(asset, "both")` for any asset the user asks about, and for each crit-5 asset (blast radius = `depended_on_by`).

## 3. Sequence
- `compute_waves` (optionally `max_assets_per_wave`, `start` = Day-1 ISO date, `wave_weeks`, `hypercare_weeks`). **Ask the user for the Day-1 date**; if omitted a date is derived from today and `params.start_defaulted` is true: say so. Waves are longest-path topological layers of the SCC-condensed graph: a dependency is always in a strictly earlier wave unless both ends are in one SCC.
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
