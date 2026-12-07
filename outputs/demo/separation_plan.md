> ⚠ **DATA PROVENANCE: DEMO / FICTIONAL data.** Fictional 30-application portfolio used for demonstration and automated tests. It is not client data. Do not present as a client plan.

# Separation Plan: Demonstration portfolio

_Generated 2026-12-06 by Separation Planner v1.1.0 · timeline start 2027-01-11 · wave length 6 weeks_

## 1. Executive summary
43 in-scope assets (27 applications) sequenced into **9 waves**; 3 circular-dependency cluster(s) require joint cutover; 0 uncovered forward boundary dependencies; top risk score 25.

## 2. Scope and method
Dependency graph (edge = *depends on*) built from applications, interfaces, datastores, infrastructure. Cycles collapsed via strongly connected components; waves are longest-path topological layers of the condensation, so wave(dependency) < wave(dependent) unless both are in one SCC. Retained (ParentCo) assets are outside the sequence and appear as boundary dependencies. Wave capacity cap: none.

## 3. Wave plan
| Wave | Cutover date | Infra/Data/Apps | Applications (bold = crit 5) | Infra & datastores | Joint-cutover clusters |
|---|---|---|---|---|---|
| 1 | 2027-02-22 | 2/0/0 | – | I03, I05 | – |
| 2 | 2027-04-05 | 3/1/0 | – | D04, I01, I02, I04 | – |
| 3 | 2027-05-17 | 1/9/1 | **A19** | D01, D02, D03, D05, D06, D07, D08, D09, D10, I06 | – |
| 4 | 2027-06-28 | 0/0/4 | **A03**, **A20**, **A26**, A27 | – | – |
| 5 | 2027-08-09 | 0/0/4 | **A01**, A21, A24, A25 | – | A01+A25 |
| 6 | 2027-09-20 | 0/0/7 | A02, **A04**, A08, A09, A17, A29, A30 | – | A29+A30 |
| 7 | 2027-11-01 | 0/0/7 | **A07**, A10, A12, A13, A14, A18, A28 | – | A13+A14 |
| 8 | 2027-12-13 | 0/0/3 | A05, A11, A23 | – | – |
| 9 | 2028-01-24 | 0/0/1 | A06 | – | – |

### Wave flow (application dependencies; arrows point from provider to consumer)
```mermaid
graph LR
  subgraph W3["Wave 3"]
    N16["A19 Identity Provider / AD"]
  end
  subgraph W4["Wave 4"]
    N2["A03 Workday HCM"]
    N17["A20 Email & Collaboration"]
    N22["A26 Integration Bus (ESB)"]
    N23["A27 Document Management"]
  end
  subgraph W5["Wave 5"]
    N0["A01 SAP S/4HANA ERP"]
    N18["A21 ITSM (ServiceNow)"]
    N20["A24 EHS Safety"]
    N21["A25 Master Data Management"]
  end
  subgraph W6["Wave 6"]
    N1["A02 Salesforce CRM"]
    N3["A04 Payroll Engine"]
    N7["A08 PLM"]
    N8["A09 Warehouse Management"]
    N14["A17 Procurement (Ariba)"]
    N25["A29 Legacy Order Managemen"]
    N26["A30 Legacy Billing"]
  end
  subgraph W7["Wave 7"]
    N6["A07 MES Plant Floor"]
    N9["A10 Transport Management"]
    N11["A12 Customer Portal"]
    N12["A13 Pricing Engine"]
    N13["A14 CPQ"]
    N15["A18 AP Automation"]
    N24["A28 Contract Management"]
  end
  subgraph W8["Wave 8"]
    N4["A05 Enterprise Data Wareho"]
    N10["A11 E-commerce Portal"]
    N19["A23 Quality Management"]
  end
  subgraph W9["Wave 9"]
    N5["A06 BI Reporting"]
  end
  N22 --> N0
  N21 --> N0
  N16 --> N1
  N22 --> N1
  N21 --> N1
  N16 --> N2
  N0 --> N3
  N2 --> N3
  N0 --> N4
  N2 --> N4
  N8 --> N4
  N6 --> N4
  N1 --> N4
  N0 --> N5
  N4 --> N5
  N22 --> N6
  N21 --> N6
  N7 --> N6
  N21 --> N7
  N23 --> N7
  N22 --> N8
  N21 --> N8
  N0 --> N8
  N0 --> N9
  N8 --> N9
  N16 --> N10
  N22 --> N10
  N8 --> N10
  N12 --> N10
  N16 --> N11
  N1 --> N11
  N25 --> N11
  N21 --> N12
  N0 --> N12
  N13 --> N12
  N1 --> N13
  N12 --> N13
  N16 --> N14
  N22 --> N14
  N0 --> N14
  N22 --> N15
  N0 --> N15
  N14 --> N15
  N16 --> N17
  N16 --> N18
  N2 --> N18
  N7 --> N19
  N6 --> N19
  N23 --> N19
  N16 --> N20
  N2 --> N20
  N22 --> N21
  N0 --> N21
  N16 --> N22
  N16 --> N23
  N23 --> N24
  N14 --> N24
  N21 --> N25
  N0 --> N25
  N26 --> N25
  N0 --> N26
  N25 --> N26
```

## 4. Circular-dependency clusters (joint cutover groups)
- **A01+A25** (wave 5): A01 SAP S/4HANA ERP; A25 Master Data Management
- **A13+A14** (wave 7): A13 Pricing Engine; A14 CPQ
- **A29+A30** (wave 6): A29 Legacy Order Management; A30 Legacy Billing

## 5. Constraint verification
✅ **0 violations** across 129 in-scope dependency edges: every dependency lands in a strictly earlier wave, SCC members share a wave.

## 6. Boundary dependencies (ParentCo ⇄ NewCo)
| Direction | From → To | Via | TSA cover |
|---|---|---|---|
| forward | A04 → A15 | interface | ✅ T03,T05 |
| forward | A06 → A16 | interface | ✅ T06 |
| forward | A18 → A15 | interface | ✅ T01,T05 |
| reverse | A15 → A01 | interface | reverse TSA candidate |
| reverse | A16 → A01 | interface | reverse TSA candidate |
| reverse | A16 → I01 | hosting | reverse TSA candidate |
| reverse | A22 → A19 | interface | reverse TSA candidate |
| reverse | I07 → I01 | infra | reverse TSA candidate |

## 7. Assumptions and open points
- Wave duration is uniform; real durations depend on asset size and rehearsal results.
- Shared assets are treated as *clone/partition* units, not moves.
- Interface direction: *provider* supplies data/service, *consumer* depends on it.
- Contract, TSA and criticality fields are taken from the imported records as-is.
- Ingestion warnings: 0 (see ingest report).

