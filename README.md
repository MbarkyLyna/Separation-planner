# Separation Planner

Decision support for IT carve-outs and divestitures. From an application portfolio export, it builds the dependency graph, sequences the separation into cutover waves, schedules the exit from transitional services, ranks separation risks, and produces the planning documents. It is built around a **Model Context Protocol (MCP) server**, so any MCP-compatible AI assistant can run the whole workflow as a guided conversation, with a person confirming every judgement call; the same engine is available from a command line.

## What it delivers

| Deliverable | Content |
|---|---|
| Separation plan | Cutover waves in dependency order, indivisible clusters (circular dependencies), boundary dependencies between retained and transferred systems |
| Cutover runbook (draft) | Per-wave prerequisites, interfaces to repoint, data moves, validation and rollback checkpoints |
| TSA exit schedule | Per service: planned exit date against the contracted term, gaps, and cost impact of extensions or early exits |
| Risk register | Rated, owner-assigned risks: circular dependencies, vendor consent and notice windows, TSA gaps, end-of-life systems, single points of failure |
| Machine-readable files | `waves.csv`, `risk_register.csv`, `tsa_exit_schedule.csv`, `run_manifest.json` (parameters, data provenance, warnings acknowledged) |

```
CSV portfolio ─► ingest (multilingual, layout-tolerant) ─► validation (fail-closed)
      ─► dependency graph ─► strongly-connected-component collapse + wave layers ─► independent constraint verifier
      ─► boundary dependencies · TSA schedule · risk register ─► deliverables
Interfaces:  MCP server (16 tools, for any MCP-compatible AI assistant) · CLI · Neo4j export/push
```

## AI-assisted workflow with MCP

The planner ships an [MCP](https://modelcontextprotocol.io) server (`separation-planner-mcp`, stdio). An MCP-compatible assistant connects to it, calls the planner's tools, and walks a user through a separation: import the portfolio, resolve mapping questions, compute the plan, review risks, and generate the documents. The assistant holds the conversation; the planner does the computation and enforces the controls, so the numbers come from the engine and not from the model.

**How a session runs**

1. The assistant imports the portfolio folder and reports the data provenance and any mapping warnings.
2. Ingestion questions go to the user: uncertain column mappings, interface direction, ambiguous numbers, category labels the lexicon cannot read. The assistant can ask the model step to propose classes for those labels, then shows every proposal.
3. Only after the user confirms does the assistant record the confirmation (`acknowledge_warnings`). Planning tools refuse to run while a blocking warning is open, so an assistant cannot skip this step.
4. The assistant computes the waves for the Day-1 date the user gives, checks the plan against all dependencies, and reviews boundary dependencies, TSA exits and risks with the user.
5. It generates the deliverables and the run manifest, which records the parameters, data provenance and every confirmed warning.

Five Agent Skills in `skills/` (methodology and guardrails, separation plan, cutover runbook, TSA exit schedule, risk register) give the assistant the workflow, the review questions to ask, and the rules it must not break, such as never confirming a warning on its own initiative.

**Tools**

| Stage | Tools |
|---|---|
| Load and map | `import_portfolio` · `set_enum_mapping` · `resolve_enum_labels_with_llm` · `acknowledge_warnings` · `validate_portfolio` |
| Explore | `list_assets` · `get_dependency_map` · `find_cycles` |
| Plan | `compute_waves` · `check_constraints` · `boundary_dependencies` · `tsa_exit_schedule` · `risk_register` |
| Deliver | `generate_deliverables` · `evaluate_against_reference` · `export_cypher` |

**Connecting an assistant**

Register the server as a stdio MCP server in the client. Generic configuration (see `.mcp.json`):
```json
{
  "mcpServers": {
    "separation-planner": {
      "command": "separation-planner-mcp",
      "env": { "SEPARATION_PLANNER_ROOTS": "/data/portfolio:/data/out" }
    }
  }
}
```
Claude Code: `claude mcp add separation-planner -e SEPARATION_PLANNER_ROOTS=/data/portfolio:/data/out -- separation-planner-mcp`

Set `ANTHROPIC_API_KEY` in the server's environment to enable `resolve_enum_labels_with_llm`; the other 15 tools need no key.

**Access control.** `SEPARATION_PLANNER_ROOTS` (path-separator-delimited) limits the directories the server may read and write; the default is the working directory. The server holds one portfolio per process.

## Quality controls

- **Fail-closed.** No plan is produced from an invalid portfolio or from an ingestion result that has not been confirmed: empty portfolios, rows without an identifier, dangling references, unreadable or ambiguous numbers, unmapped files, and uncertain column or label mappings all stop the run with a specific message. Confirmed items are acknowledged explicitly and recorded in `run_manifest.json`.
- **Interface direction is never guessed silently.** A flipped dependency reverses the wave order, so direction inferred from column position requires confirmation.
- **Independent verification.** A separate verifier checks every dependency against the final wave assignment and the wave capacity limit. It is unit-tested against deliberately corrupted plans.
- **Data provenance.** A `provenance.yaml` next to the data (`source: real | demo | synthetic`) is stamped on every deliverable. Anything other than `real` carries a visible banner.
- **Security.** The MCP server reads and writes only inside configured directories, rejects malformed protocol messages, and keeps the previous session intact when an import fails. Exports neutralise spreadsheet-formula injection; Neo4j writes are parameterised.
- **Language model use is bounded.** The optional model step only proposes classes for category labels the lexicon cannot read (for example a "scope" column in an unsupported language). It receives the column header and those labels only, answers through a schema-restricted tool call, is validated in code, applies only high-confidence answers, and every applied answer requires human confirmation.

## Requirements

Python 3.10 or later. Optional: Neo4j 5 (graph export and push), an Anthropic API key (model-assisted label resolution), an MCP-capable client such as Claude Code or Claude Desktop.

## Quick start

```bash
pip install -e ".[viz,neo4j,mcp]"
separation-planner run --data <portfolio-folder> --out out/ --start 2027-03-01
```

Exit codes: `0` success · `1` not ready (validation errors or unconfirmed warnings) · `2` unreadable input or constraint violation.

| Option | Purpose |
|---|---|
| `--start YYYY-MM-DD` | Day-1 date. If omitted, the first Monday at least 8 weeks out is used and flagged in the manifest |
| `--wave-weeks`, `--hypercare-weeks`, `--max-per-wave` | Wave length, hypercare period, capacity cap |
| `--as-of YYYY-MM-DD` | Analysis date (pin it for reproducible output) |
| `--acknowledge CODE…` | Warning codes a person has confirmed (`all` accepts everything) |
| `--llm-resolve` | Let the model propose classes for unmapped labels (requires `ANTHROPIC_API_KEY`) |
| `--reference plan.yaml` | Compare the plan with a reference plan |

Other commands: `separation-planner evaluate`, `separation-planner cypher`, `separation-planner push`.

### Input
One folder of CSV/TSV files (UTF-8 or Windows-1252, any common delimiter). Only `applications` is mandatory.

| File | Columns (required in bold) |
|---|---|
| `applications` | **app_id**, **name**, **scope** (carve / retain / shared), domain, criticality (1–5), hosting, eol_year, depends_on |
| `interfaces` | provider, consumer, interface_id, protocol |
| `datastores` | **ds_id**, name, owner, hosted_on, users, classification |
| `infrastructure` | **infra_id**, name, type, scope, depends_on |
| `contracts` | **contract_id**, **covers**, vendor, assignable (yes / no / consent), change_of_control, annual_cost_keur, notice_months |
| `tsa_services` | **tsa_id**, **supports**, name, monthly_cost_keur, term_months |

Column names and category labels are recognised in English, German, French and Spanish, and by content in other languages. Dependencies are given either one per row in `interfaces` or as a list on each application. Identifiers are case-sensitive.

### Model configuration
`ANTHROPIC_API_KEY` (required for the model step), `SEPARATION_PLANNER_LLM_MODEL` (default `claude-sonnet-5-5`), `ANTHROPIC_BASE_URL` (optional gateway or proxy).

## Neo4j

```bash
export NEO4J_PASSWORD='…'
make neo4j-up
separation-planner push --uri bolt://localhost:7687 --user neo4j --data <portfolio-folder> [--replace]
```
The push writes in batched, parameterised transactions and is idempotent (re-running does not duplicate nodes or relationships). `--replace` first clears existing Asset, Contract and TSAService nodes. `neo4j/queries.cypher` holds example queries.

## Testing and continuous integration

`make test` runs the unit and regression suite. `make test-integration` runs tests against real services:

| Test | Runs against | Enabled by |
|---|---|---|
| Neo4j push, idempotency, direction | A real Neo4j server | `NEO4J_URI`, `NEO4J_USER`, `NEO4J_PASSWORD` |
| Model-assisted label resolution | The Anthropic API | `ANTHROPIC_API_KEY` |
| MCP conformance | The official MCP Python SDK client over stdio | `pip install mcp` |

The CI pipeline (Python 3.10–3.13) starts a Neo4j service container, runs all of the above, lints, verifies that the committed demo output is current, and verifies that the built wheel contains the report templates.

## Verification results

**Sequencing on real dependency graphs** (`make bench`)

| Graph | Nodes | Edges | Cycles (SCC > 1) | Waves | Violations | Independent oracle agrees |
|---|---|---|---|---|---|---|
| Installed Python packages | 130 | 173 | 0 | 5 | 0 | yes |
| Python standard-library imports | 513 | 2,061 | 7 (largest 214 modules) | 8 | 0 | yes |
| Demonstration portfolio | 43 in scope | 129 | 3 | 9 | 0 | yes |

The oracle is a different algorithm (Kahn generations of the reversed condensation). The wave count equals the longest dependency chain, the minimum possible for a strict ordering. Strongly connected components are computed with `networkx` (286 ms on a synthetic 100,000-node graph).

**Scale.** Ingestion of a 5,000-application portfolio takes about 1.4 s and analysis 0.3 s; 20,000 applications take about 4 s and 2 s.

**Ingestion across languages and layouts** (`benchmarks/results/ingest.md`)

| Input group | Column mapping F1 | Table detection | Plan identical without intervention | Stopped for confirmation | Silently wrong |
|---|---|---|---|---|---|
| English, German, French, Spanish | 1.000 | 1.000 | 4/4 | 0/4 | 0/4 |
| Italian, Dutch (standard and adjacency layouts) | 1.000 | 1.000 | 0/4 | 4/4 | 0/4 |
| Portuguese, Swedish (standard and adjacency layouts) | 1.000 | 1.000 | 0/4 | 4/4 | 0/4 |

For languages outside the lexicon, columns are mapped correctly but category labels (for example "partilhado" for *shared*) cannot be classified safely without help, so the run stops. After the labels are resolved and confirmed, the resulting plan is identical to the reference in 12/12 cases.

**Agreement with a reference plan** (demonstration portfolio, `outputs/demo/evaluation.md`): wave-order agreement (Kendall τ-b) 0.90, cycle recovery 1.0, TSA exit-order agreement 0.94, top-10 risk-asset recall 0.80. The engine reports 0 constraint violations.

## Scope and limitations

- **Data.** The bundled portfolio (`data/portfolio`) is a fictional demonstration set, labelled as such. The agreement figures above refer to a reference plan prepared for that set. Acceptance on a client portfolio should compare the output with a plan from the client's separation team.
- **Model.** Waves have uniform length; no effort or cost is modelled per asset, so timelines are schematic. TSA terms are assumed to start on Day 1. Dependencies that run through retained assets are reported as boundary dependencies rather than sequenced.
- **Risk rules** are generic and transparent; they do not model plant-floor (OT) criticality.
- **Input.** CSV/TSV only. Interface direction inferred from column position needs confirmation.
- **MCP server.** One portfolio per server process (stdio, single client).

## Repository layout

`src/separation_planner/` engine, ingestion, planning, reports, MCP server, Neo4j, model step · `skills/` Agent Skills · `data/` demonstration portfolio, reference plan, real-graph snapshots · `benchmarks/` · `tests/` · `neo4j/` · `outputs/demo/` sample deliverables · `scripts/`

## License

MIT. See `LICENSE`.
