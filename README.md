# Separation Planner: AI-assisted carve-out planning (MCP + Neo4j)

Models an application portfolio (applications, interfaces, data stores, infrastructure, contracts, TSA services) as a **dependency graph**, exposes it through a **Model Context Protocol server**, **sequences** the separation (circular dependencies collapsed via strongly connected components, waves = topological layers, independently verified), and ships **Agent Skills** that turn the result into a separation plan, cutover runbook draft, TSA exit schedule and risk register, evaluated against a hand-built reference plan.

```
CSV portfolio ─► ingest (multilingual, layout-robust, content-typed) ─► validate (fail-closed)
      ─► graph (NetworkX; Cypher export for Neo4j) ─► SCC collapse + wave layers ─► constraint verifier
      ─► boundary deps · TSA schedule · risk register ─► 4 deliverables (templates live in skills/)
                         ▲
        MCP server (14 tools, stdio JSON-RPC) ◄── Agent Skills drive the workflow
```

## Quick start
```bash
pip install -r requirements.txt            # networkx, scipy, pyyaml  (matplotlib optional)
make all                                   # data → tests → demo run → benchmarks
python -m separation_planner.cli run --data data/portfolio --out outputs/demo --reference data/reference/expert_plan.yaml
python -m separation_planner.mcp_server    # MCP over stdio; config example in .mcp.json
```
Demo outputs are committed in `outputs/demo/` (plan, runbook, TSA schedule, risk register, evaluation, `wave_plan.png`).

## What is real and what is not (read this)
| Item | Status |
|---|---|
| 30-application portfolio | **Fictional by design.** Real carve-out portfolios are confidential. Generated deterministically by `data/generate_reference_portfolio.py`. |
| Engine validation data | **Real**: (a) the dependency graph of the 130 installed Python packages, (b) the import graph of the Python standard library parsed from source with `ast` (513 modules, 2,061 edges, 7 real cycles). Snapshots in `data/real/`; regenerate with `--live`. |
| Reference "expert" plan | **Authored by the project author before running the engine, not an independent human expert.** Replace `data/reference/expert_plan.yaml` with a practitioner's plan for a meaningful evaluation. |
| Held-out languages/layouts | **Synthetic re-skins** of the same content (headers/enums translated by the author, shuffled columns/rows, `;` delimiter, decimal commas, adjacency-list layout). Tests ingestion robustness, not messy real exports (merged cells, Excel, abbreviations). |
| Neo4j | Cypher export is unit-tested; **live push is untested** (no Neo4j in the build environment). `neo4j/queries.cypher` includes a GDS SCC query. |
| MCP | Implemented as a **stdlib JSON-RPC server** (the `mcp` SDK was not installable offline). Tested over stdio; not yet tested against Claude Desktop / Claude Code clients. |

## Results (all reproducible with `make bench` / `make run`)

**1. Sequencing engine on real graphs** (`benchmarks/real_*.py`)
| Graph | Nodes | Edges | SCCs>1 | Waves | Violations | Independent oracle agrees |
|---|---|---|---|---|---|---|
| Installed Python packages (real) | 130 | 173 | 0 | 5 | 0 | ✅ |
| Python stdlib imports (real) | 513 | 2,061 | 7 (largest 214) | 8 | 0 | ✅ |
| Reference portfolio (fictional) | 43 in-scope | 129 | 3 (A01+A25, A13+A14, A29+A30) | 9 | 0 | ✅ |

The oracle is Kahn generations of the reversed condensation, a different algorithm. Wave count equals longest dependency chain, which is the minimum for strict ordering (unit-tested). The package graph is acyclic; cycle handling is exercised by the stdlib graph and the portfolio.

**2. SCC implementation benchmark** (`benchmarks/results/scc.md`), identical partitions on all graphs. `networkx` was fastest (0.19 ms on the package graph, 0.91 ms on stdlib, 286 ms on a 100k-node synthetic graph) versus Kosaraju (544 ms) and a hand-written iterative Tarjan (530 ms), so it is the engine's implementation.

**3. Ingestion: in-distribution vs out-of-distribution** (`benchmarks/results/ingest.md`). Matchers: M0 exact names → M1 +multilingual lexicon (EN/DE/FR/ES) → M2 +fuzzy cognates → M3 +content typing → **M4 +structural typing** (uniqueness, enum class count, elimination, content-based table detection). Process, stated honestly: v1 results were measured first (`ingest_v1_baseline_before_tuning.md`: zero-shot IT/NL column F1 ≤ 0.84 and *silently wrong plans*); fixes were developed on IT/NL; **PT/SV were then added as fresh, untouched languages** for the real held-out test.

| Matcher | Group | Column F1 | Table detection | Plan identical zero-shot | Fail-closed block | **Silently wrong** | Identical after resolving enum labels* |
|---|---|---|---|---|---|---|---|
| M0 exact | dev (EN/DE/FR/ES) | 0.264 | 0.375 | 1/4 | 0/4 | 3/4 | 1/4 |
| M0 exact | fresh held-out PT/SV | 0.000 | 0.042 | 0/4 | 0/4 | 4/4 | 0/4 |
| M3 content | fresh held-out PT/SV | 0.795 | 0.817 | 0/4 | 4/4 | 0/4 | 2/4 |
| **M4 structural (default)** | dev | **1.000** | 1.000 | 4/4 | 0/4 | 0/4 | 4/4 |
| **M4 structural (default)** | **fresh held-out PT/SV** | **1.000** | **1.000** | 0/4 | 4/4 | **0/4** | **4/4** |

\*Oracle labels, i.e. what the agent supplies through `set_enum_mapping` (1-8 labels per dataset). **Zero-shot, unseen-language portfolios are blocked, not planned.** The matcher cannot safely infer that "partilhado" means *shared*, and guessing scope silently corrupts the plan. The skill tells the agent to translate only unambiguous labels and ask otherwise. Column mapping itself generalised fully; the semantic enum step is the remaining gap.

**4. Plan vs hand-built reference** (`outputs/demo/evaluation.md`)
- Kendall τ-b on application waves **0.90** (Spearman 0.94); exact wave match after dense re-ranking 81.5% (the reference deliberately defers customer-facing/audit-sensitive systems)
- SCC recovery P/R/F1 **1.0/1.0/1.0**; TSA exit-order τ-b **0.94**
- Top-risk-asset recall@10 **0.80** (@5 0.40). The rule engine ranks the MES (OT, crit 5) and PLM below the reference because no rule models plant-floor criticality
- Engine violations **0**; the **reference plan has 1**: it puts A21 in the same wave as its dependency A03. The verifier caught an error in the hand-built plan.

## MCP tools
`import_portfolio` · `set_enum_mapping` · `validate_portfolio` · `list_assets` · `get_dependency_map` · `find_cycles` · `compute_waves` · `check_constraints` · `boundary_dependencies` · `tsa_exit_schedule` · `risk_register` · `generate_deliverables` · `evaluate_against_reference` · `export_cypher`

## Agent Skills (`skills/`)
`separation-methodology` (workflow + guardrails) · `separation-plan` · `cutover-runbook` · `tsa-exit-schedule` · `risk-register`. Each skill's `templates/` folder is the single source of truth: the Python renderer reads those same templates.

## Design decisions worth knowing
- **Fail closed.** `analyse()` raises `PortfolioNotReady` on any validation error rather than planning from partial data. The v1 benchmark showed the alternative silently produced wrong plans.
- **Direction is never decided by content.** `provider`/`consumer` come from headers, else column order with an explicit "CONFIRM" warning. A flipped edge reverses the wave order.
- **Verifier is separate from the sequencer** and is unit-tested against tampered plans.
- Wave durations are uniform and TSA/risk rules are simple and inspectable by design; they are decision support, not forecasts.

## Known limitations
Interface direction by column order is a heuristic. Risk rules are generic. The model has no durations/effort/cost per asset, so the timeline is schematic. No CSV-only layouts beyond the tested ones (no Excel). Not benchmarked against a real client portfolio.

## Layout
`src/separation_planner/` engine, ingestion, planning, reports, MCP, Neo4j · `skills/` · `data/` · `benchmarks/` (+`results/`) · `tests/` (24 tests, `make test`) · `neo4j/` · `outputs/demo/`
