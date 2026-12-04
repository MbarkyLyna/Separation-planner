# Separation Planner: AI-Assisted IT Carve-Out Planning (MCP + Neo4j)

## Overview

Separation Planner is an AI-assisted decision-support platform for planning IT separation during corporate carve-outs, divestitures, and organizational restructuring.

It models an enterprise application portfolio—including applications, interfaces, data stores, infrastructure, contracts, and Transitional Service Agreement (TSA) services—as a dependency graph. The platform validates portfolio data, identifies circular dependencies, determines separation sequencing, verifies planning constraints, and generates structured separation deliverables.

The solution combines graph-based dependency analysis, a Model Context Protocol (MCP) server, Neo4j-compatible graph export, and specialized Agent Skills to support the production of:

- IT separation plans
- Application cutover runbooks
- TSA exit schedules
- Separation risk registers

The sequencing engine uses Strongly Connected Component (SCC) analysis to identify interdependent assets, collapses circular dependencies, and calculates execution waves through topological ordering. An independent verification process validates the resulting sequence against dependency constraints.

### Architecture

```text
CSV Portfolio
     │
     ▼
Portfolio Ingestion
(Multilingual, Layout-Robust, Content-Typed)
     │
     ▼
Data Validation
(Fail-Closed Validation)
     │
     ▼
Dependency Graph
(NetworkX / Neo4j Cypher Export)
     │
     ▼
SCC Detection & Condensation
     │
     ▼
Separation Wave Calculation
(Topological Ordering)
     │
     ▼
Independent Constraint Verification
     │
     ├── Boundary Dependencies
     ├── TSA Exit Schedule
     └── Risk Register
     │
     ▼
Separation Deliverables
     ├── Separation Plan
     ├── Cutover Runbook
     ├── TSA Exit Schedule
     └── Risk Register

MCP Server (14 Tools)
     │
     ▼
Agent Skills
     │
     ▼
Workflow Orchestration & Deliverable Generation
```

## Quick Start

### Installation

```bash
pip install -r requirements.txt
```

Dependencies include NetworkX, SciPy, and PyYAML. Matplotlib is optional.

### Execute the Complete Pipeline

```bash
make all
```

This executes portfolio generation, validation tests, the demonstration workflow, and benchmarks.

### Run the Separation Planner

```bash
python -m separation_planner.cli run \
  --data data/portfolio \
  --out outputs/demo \
  --reference data/reference/expert_plan.yaml
```

### Start the MCP Server

```bash
python -m separation_planner.mcp_server
```

The MCP server communicates through stdio using JSON-RPC. An example configuration is provided in `.mcp.json`.

Demonstration deliverables are available in `outputs/demo/`, including the separation plan, cutover runbook, TSA schedule, risk register, evaluation report, and wave visualization.

## Data Sources and Validation Scope

The solution has been evaluated using both synthetic enterprise portfolio data and real software dependency graphs.

| Component | Data Source | Validation Scope |
|---|---|---|
| Enterprise portfolio | Deterministically generated 30-application portfolio | Functional validation of ingestion, dependency modeling, sequencing, and deliverable generation |
| Python package graph | 130 installed Python packages | Validation against real package dependency relationships |
| Python standard library graph | Source-parsed import relationships across 513 modules and 2,061 edges | Validation of dependency sequencing and circular dependency detection |
| Reference separation plan | Project-authored reference plan established before engine execution | Comparative evaluation of sequencing, SCC detection, TSA ordering, and risk identification |
| Multilingual ingestion | Synthetic EN, DE, FR, ES, IT, NL, PT, and SV portfolio variants | Evaluation of language and layout robustness |
| Neo4j integration | Cypher export and graph queries | Unit-tested export; live Neo4j integration remains unverified |
| MCP integration | Standard-library JSON-RPC implementation | Stdio protocol testing; external MCP client compatibility remains unverified |

The enterprise portfolio is synthetic because operational carve-out portfolios typically contain confidential business and technology information.

The reference plan is an internally authored benchmark rather than an independently validated practitioner assessment. Consequently, comparative evaluation measures agreement with the reference methodology rather than absolute separation-planning accuracy.

The multilingual datasets preserve the underlying portfolio content while varying headers, enumerations, column ordering, delimiters, decimal formats, and table structures. These datasets evaluate controlled ingestion robustness and do not establish performance on arbitrary real-world enterprise exports.

## Performance and Validation Results

### 1. Dependency Sequencing

The sequencing engine was evaluated against three dependency graphs.

| Dataset | Nodes | Edges | Multi-Node SCCs | Execution Waves | Constraint Violations | Independent Oracle Agreement |
|---|---:|---:|---:|---:|---:|---|
| Installed Python packages | 130 | 173 | 0 | 5 | 0 | Pass |
| Python standard library | 513 | 2,061 | 7 (largest: 214) | 8 | 0 | Pass |
| Enterprise reference portfolio | 43 in-scope | 129 | 3 | 9 | 0 | Pass |

The independent verification oracle uses Kahn's algorithm on the reversed condensation graph, providing an alternative implementation for validating the calculated execution waves.

Wave count corresponds to the longest dependency chain and represents the minimum number of layers under strict dependency ordering.

The evaluation confirms that the engine correctly handles both acyclic dependency structures and graphs containing circular dependencies.

### 2. Strongly Connected Component Performance

Benchmark results are documented in `benchmarks/results/scc.md`.

NetworkX was selected as the production SCC implementation following comparative benchmarking.

| Algorithm | Package Graph | Standard Library Graph | 100K-Node Synthetic Graph |
|---|---:|---:|---:|
| NetworkX | 0.19 ms | 0.91 ms | 286 ms |
| Kosaraju | 544 ms | Not reported | Not reported |
| Iterative Tarjan | 530 ms | Not reported | Not reported |

All implementations produced identical SCC partitions on the evaluated graphs.

### 3. Multilingual Portfolio Ingestion

The ingestion pipeline progressively combines:

- M0: Exact header matching
- M1: Multilingual terminology matching (EN, DE, FR, ES)
- M2: Fuzzy cognate matching
- M3: Content-based typing
- M4: Structural typing, including uniqueness, enumeration classes, elimination rules, and table detection

The final M4 implementation is the default ingestion configuration.

#### Held-Out Evaluation

The evaluation distinguishes development languages from previously unseen languages.

Italian and Dutch were used during the initial development and refinement cycle. Portuguese and Swedish were subsequently introduced as untouched held-out languages.

| Matcher | Dataset | Column F1 | Table Detection | Identical Zero-Shot Plans | Fail-Closed Blocks | Silently Incorrect Plans | Identical After Enum Resolution |
|---|---|---:|---:|---:|---:|---:|---:|
| M0 Exact | Development | 0.264 | 0.375 | 1/4 | 0/4 | 3/4 | 1/4 |
| M0 Exact | Held-out PT/SV | 0.000 | 0.042 | 0/4 | 0/4 | 4/4 | 0/4 |
| M3 Content | Held-out PT/SV | 0.795 | 0.817 | 0/4 | 4/4 | 0/4 | 2/4 |
| **M4 Structural** | **Development** | **1.000** | **1.000** | **4/4** | **0/4** | **0/4** | **4/4** |
| **M4 Structural** | **Held-out PT/SV** | **1.000** | **1.000** | **0/4** | **4/4** | **0/4** | **4/4** |

Enumeration resolution is evaluated separately from structural column mapping. The agent supplies semantic mappings through `set_enum_mapping`, with 1–8 labels per dataset.

The held-out evaluation demonstrates an important distinction:

- Structural column mapping generalizes across the tested unseen languages.
- Semantic enumeration interpretation requires additional information.
- When enumeration semantics cannot be established reliably, the pipeline blocks planning rather than generating potentially incorrect separation decisions.

This fail-closed behavior prevents ambiguous classifications from propagating into downstream planning outputs.

### 4. Separation Plan Evaluation

The generated separation plan was compared against the reference plan.

Detailed metrics are available in `outputs/demo/evaluation.md`.

| Evaluation Metric | Result |
|---|---:|
| Application wave ranking — Kendall τ-b | 0.90 |
| Application wave ranking — Spearman | 0.94 |
| Exact wave agreement after dense re-ranking | 81.5% |
| SCC recovery — Precision | 1.00 |
| SCC recovery — Recall | 1.00 |
| SCC recovery — F1 | 1.00 |
| TSA exit-order ranking — Kendall τ-b | 0.94 |
| Top-risk-asset recall@5 | 0.40 |
| Top-risk-asset recall@10 | 0.80 |
| Engine constraint violations | 0 |

The wave-ranking differences reflect variations in sequencing priorities, particularly the deliberate deferral of customer-facing and audit-sensitive systems in the reference plan.

Risk identification shows strong overlap at the top ten assets. However, the current rule engine does not explicitly model plant-floor criticality, resulting in lower prioritization of Manufacturing Execution Systems (MES) and Product Lifecycle Management (PLM) assets relative to the reference.

The constraint verifier also identified one dependency-ordering violation in the reference plan: application A21 was scheduled in the same wave as its dependency A03.

## MCP Interface

The platform exposes 14 tools through its MCP server, enabling structured access to portfolio ingestion, graph analysis, sequencing, verification, and deliverable generation.

| Tool | Function |
|---|---|
| `import_portfolio` | Import portfolio datasets |
| `set_enum_mapping` | Define semantic mappings for enumeration values |
| `validate_portfolio` | Validate portfolio completeness and consistency |
| `list_assets` | Retrieve modeled portfolio assets |
| `get_dependency_map` | Retrieve dependency relationships |
| `find_cycles` | Identify circular dependencies |
| `compute_waves` | Calculate separation execution waves |
| `check_constraints` | Verify sequencing constraints |
| `boundary_dependencies` | Identify dependencies crossing separation boundaries |
| `tsa_exit_schedule` | Generate TSA exit sequencing |
| `risk_register` | Identify and prioritize separation risks |
| `generate_deliverables` | Generate separation documentation |
| `evaluate_against_reference` | Compare results against a reference plan |
| `export_cypher` | Export the dependency graph as Neo4j-compatible Cypher |

## Agent Skills

The platform includes five specialized Agent Skills in `skills/`:

| Skill | Responsibility |
|---|---|
| `separation-methodology` | Defines the separation workflow, methodology, and execution guardrails |
| `separation-plan` | Produces the application separation plan |
| `cutover-runbook` | Structures application cutover activities |
| `tsa-exit-schedule` | Produces the TSA exit schedule |
| `risk-register` | Structures and prioritizes separation risks |

Each skill contains reusable templates. These templates serve as the single source of truth for both agent-generated outputs and Python-based document rendering.

## Technical Design and Controls

### Fail-Closed Validation

Portfolio analysis is blocked when validation errors are detected. The `analyse()` operation raises `PortfolioNotReady` rather than proceeding with incomplete or ambiguous input data.

This control prevents invalid portfolio structures from propagating into separation decisions.

### Dependency Direction Control

Dependency direction is derived from explicit provider/consumer headers where available. When headers are unavailable, column ordering is used with an explicit confirmation warning.

This control is important because reversing a dependency relationship can change the calculated execution sequence.

### Independent Constraint Verification

The constraint verifier is implemented separately from the sequencing engine and is tested against deliberately modified plans.

This separation provides an independent validation layer for identifying dependency-ordering violations.

### Transparent Planning Assumptions

Wave durations are uniform, while TSA and risk prioritization rely on explicit, inspectable rules.

These assumptions support reproducibility and explainability. The resulting outputs are decision-support artifacts rather than predictive forecasts or substitutes for practitioner assessment.

## Current Validation Boundaries

The current implementation establishes functional capability across controlled portfolio datasets and real software dependency graphs. The following areas remain outside the validated scope:

| Area | Current Status |
|---|---|
| Arbitrary enterprise spreadsheet ingestion | Not established; evaluation covers controlled CSV layouts |
| Live Neo4j deployment | Cypher export is unit-tested; live integration is unverified |
| External MCP client compatibility | Stdio JSON-RPC is tested; Claude Desktop and Claude Code compatibility is unverified |
| Independent practitioner benchmarking | Reference plan is project-authored |
| Semantic interpretation of unseen enumeration values | Requires explicit mapping or confirmation |
| Enterprise-specific operational criticality | Not fully represented in the current risk rules |
| Real-world separation outcome prediction | Not evaluated |

These boundaries define the scope of the current validation evidence and identify areas for further integration and evaluation.

## Repository Structure

```text
src/
  separation_planner/
    Engine, ingestion, planning, reporting,
    MCP server, and Neo4j integration

skills/
  Separation methodology and deliverable-generation skills

data/
  Portfolio datasets, reference plans,
  multilingual variants, and real dependency graphs

benchmarks/
  Benchmark implementations and results

tests/
  Automated validation tests

neo4j/
  Cypher queries and graph operations

outputs/
  demo/
    Generated separation plan
    Cutover runbook
    TSA exit schedule
    Risk register
    Evaluation report
    Wave visualization
```

## Reproducibility

The project includes automated tests, benchmark scripts, deterministic portfolio generation, and reproducible demonstration outputs.

```bash
make test
make bench
make run
```

The complete pipeline can be executed using:

```bash
make all
```

The current test suite contains 24 tests covering ingestion, dependency modeling, sequencing, constraint verification, and related functionality.
