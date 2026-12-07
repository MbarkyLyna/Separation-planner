> ⚠ **DATA PROVENANCE: DEMO / FICTIONAL data.** Fictional 30-application portfolio used for demonstration and automated tests. It is not client data. Do not present as a client plan.

# Risk Register: Demonstration portfolio

_Score = Likelihood (1-5) × Impact (1-5). Critical ≥ 20, High ≥ 12, Medium ≥ 6._

## Heatmap (count of risks)
| L \\ I | 1 | 2 | 3 | 4 | 5 |
|---|---|---|---|---|---|
| 5 |  |  |  | 2 | 1 |
| 4 |  |  | 2 | 8 | 6 |
| 3 |  |  | 2 | 7 | 10 |
| 2 |  |  |  |  |  |
| 1 |  |  |  |  |  |

## Top assets by aggregated risk
| Asset | Σ score | max | # risks |
|---|---|---|---|
| A01 SAP S/4HANA ERP | 86 | 20 | 5 |
| A25 Master Data Management | 80 | 20 | 5 |
| A19 Identity Provider / AD | 75 | 25 | 4 |
| A03 Workday HCM | 71 | 20 | 4 |
| A13 Pricing Engine | 64 | 20 | 4 |
| A20 Email & Collaboration | 60 | 25 | 3 |
| A26 Integration Bus (ESB) | 50 | 20 | 3 |
| A04 Payroll Engine | 40 | 20 | 2 |
| A29 Legacy Order Management | 33 | 12 | 3 |
| A30 Legacy Billing | 33 | 12 | 3 |

## Register
| ID | Rating | Score | L×I | Category | Subjects | Description | Mitigation | Owner |
|---|---|---|---|---|---|---|---|---|
| RSK-001 | Critical | 25 | 5×5 | Contract consent | A19,A20 | K04 Microsoft EA: assignability=no, change-of-control=yes; vendor consent or re-papering needed (12 mo notice). | Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback. | TBD |
| RSK-002 | Critical | 20 | 4×5 | Circular dependency | A01,A25 | A01, A25 depend on each other and cannot be sequenced independently; joint cutover required. | Cut over as one unit with a rehearsed rollback, or decouple via a temporary interface contract/anti-corruption layer first. | TBD |
| RSK-003 | Critical | 20 | 4×5 | Contract consent | A01,A25 | K01 SAP SE: assignability=consent, change-of-control=yes; vendor consent or re-papering needed (6 mo notice). | Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback. | TBD |
| RSK-004 | Critical | 20 | 4×5 | Contract consent | A03,A04 | K03 Workday: assignability=consent, change-of-control=yes; vendor consent or re-papering needed (6 mo notice). | Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback. | TBD |
| RSK-005 | Critical | 20 | 5×4 | Contract consent | A08 | K07 Dassault Systemes: assignability=no, change-of-control=yes; vendor consent or re-papering needed (9 mo notice). | Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback. | TBD |
| RSK-006 | Critical | 20 | 5×4 | Contract consent | A13 | K10 Oracle: assignability=no, change-of-control=yes; vendor consent or re-papering needed (12 mo notice). | Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback. | TBD |
| RSK-007 | Critical | 20 | 4×5 | Contract consent | A26 | K12 MuleSoft: assignability=consent, change-of-control=yes; vendor consent or re-papering needed (6 mo notice). | Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback. | TBD |
| RSK-008 | Critical | 20 | 4×5 | Contract notice window | A19,A20 | K04 Microsoft EA: 12 months' notice is needed before the earliest cutover (2027-05-17); the latest notice date 2026-05-17 is already past (as of 2026-12-06). | Serve notice / start re-papering now, or defer the covered waves, or secure a TSA/extension that bridges the notice period. | TBD |
| RSK-009 | Critical | 20 | 4×5 | TSA gap | A03,A04 | T03 Payroll processing: planned exit 2027-10-18 is 0.2 months after TSA term end 2027-10-11. | Negotiate extension option now (cost ≈ 9.0 kEUR) or pull supported waves forward. | TBD |
| RSK-010 | High | 16 | 4×4 | Circular dependency | A13,A14 | A13, A14 depend on each other and cannot be sequenced independently; joint cutover required. | Cut over as one unit with a rehearsed rollback, or decouple via a temporary interface contract/anti-corruption layer first. | TBD |
| RSK-011 | High | 16 | 4×4 | Contract consent | A17,A18 | K09 SAP Ariba: assignability=consent, change-of-control=yes; vendor consent or re-papering needed (3 mo notice). | Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback. | TBD |
| RSK-012 | High | 16 | 4×4 | Contract notice window | A13 | K10 Oracle: 12 months' notice is needed before the earliest cutover (2027-11-01); the latest notice date 2026-11-01 is already past (as of 2026-12-06). | Serve notice / start re-papering now, or defer the covered waves, or secure a TSA/extension that bridges the notice period. | TBD |
| RSK-013 | High | 16 | 4×4 | Contract notice window | I05 | K14 Deutsche Telekom: 12 months' notice is needed before the earliest cutover (2027-02-22); the latest notice date 2026-02-22 is already past (as of 2026-12-06). | Serve notice / start re-papering now, or defer the covered waves, or secure a TSA/extension that bridges the notice period. | TBD |
| RSK-014 | High | 16 | 4×4 | Shared regulated data | A01,D01 | D01 ERP Database is shared across the boundary and classified financial; data split needs legal basis and reconciliation. | Define data-partitioning rules with Legal/DPO; run dry-run migrations with reconciliation counts. | TBD |
| RSK-015 | High | 16 | 4×4 | Shared regulated data | A03,D06 | D06 HR Master Data is shared across the boundary and classified personal; data split needs legal basis and reconciliation. | Define data-partitioning rules with Legal/DPO; run dry-run migrations with reconciliation counts. | TBD |
| RSK-016 | High | 16 | 4×4 | Shared regulated data | A25,D10 | D10 Customer Master is shared across the boundary and classified personal; data split needs legal basis and reconciliation. | Define data-partitioning rules with Legal/DPO; run dry-run migrations with reconciliation counts. | TBD |
| RSK-017 | High | 16 | 4×4 | TSA gap | A05,A06 | T06 Group reporting feed: planned exit 2028-02-21 is 7.4 months after TSA term end 2027-07-11. | Negotiate extension option now (cost ≈ 111.0 kEUR) or pull supported waves forward. | TBD |
| RSK-018 | High | 15 | 3×5 | Contract consent | A07 | K06 Siemens Opcenter: assignability=consent, change-of-control=no; vendor consent or re-papering needed (6 mo notice). | Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback. | TBD |
| RSK-019 | High | 15 | 3×5 | End of life | A07 | A07 MES Plant Floor reaches end of life in 2028; migrating a sunset system doubles effort. | Decide migrate-vs-retire early; avoid investing in a NewCo clone of a retiring system. | TBD |
| RSK-020 | High | 15 | 3×5 | Shared system split | A01 | A01 SAP S/4HANA ERP is shared (crit 5); NewCo needs a clone/partition, not a move. | Choose clone-and-trim vs. greenfield; fix cut-off date for data copy. | TBD |
| RSK-021 | High | 15 | 3×5 | Shared system split | A03 | A03 Workday HCM is shared (crit 5); NewCo needs a clone/partition, not a move. | Choose clone-and-trim vs. greenfield; fix cut-off date for data copy. | TBD |
| RSK-022 | High | 15 | 3×5 | Shared system split | A19 | A19 Identity Provider / AD is shared (crit 5); NewCo needs a clone/partition, not a move. | Choose clone-and-trim vs. greenfield; fix cut-off date for data copy. | TBD |
| RSK-023 | High | 15 | 3×5 | Shared system split | A20 | A20 Email & Collaboration is shared (crit 5); NewCo needs a clone/partition, not a move. | Choose clone-and-trim vs. greenfield; fix cut-off date for data copy. | TBD |
| RSK-024 | High | 15 | 3×5 | Shared system split | A26 | A26 Integration Bus (ESB) is shared (crit 5); NewCo needs a clone/partition, not a move. | Choose clone-and-trim vs. greenfield; fix cut-off date for data copy. | TBD |
| RSK-025 | High | 15 | 3×5 | Single point of failure | A01 | A01 SAP S/4HANA ERP is a direct dependency of 11 in-scope assets. | Separate early, stand up with redundancy, and freeze interface changes during dependent waves. | TBD |
| RSK-026 | High | 15 | 3×5 | Single point of failure | A19 | A19 Identity Provider / AD is a direct dependency of 10 in-scope assets. | Separate early, stand up with redundancy, and freeze interface changes during dependent waves. | TBD |
| RSK-027 | High | 15 | 3×5 | Single point of failure | A26 | A26 Integration Bus (ESB) is a direct dependency of 8 in-scope assets. | Separate early, stand up with redundancy, and freeze interface changes during dependent waves. | TBD |
| RSK-028 | High | 12 | 4×3 | Circular dependency | A29,A30 | A29, A30 depend on each other and cannot be sequenced independently; joint cutover required. | Cut over as one unit with a rehearsed rollback, or decouple via a temporary interface contract/anti-corruption layer first. | TBD |
| RSK-029 | High | 12 | 3×4 | Contract consent | A02,A14 | K02 Salesforce: assignability=consent, change-of-control=no; vendor consent or re-papering needed (3 mo notice). | Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback. | TBD |
| RSK-030 | High | 12 | 3×4 | Contract consent | I05 | K14 Deutsche Telekom: assignability=consent, change-of-control=no; vendor consent or re-papering needed (12 mo notice). | Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback. | TBD |
| RSK-031 | High | 12 | 3×4 | End of life | A13 | A13 Pricing Engine reaches end of life in 2027; migrating a sunset system doubles effort. | Decide migrate-vs-retire early; avoid investing in a NewCo clone of a retiring system. | TBD |
| RSK-032 | High | 12 | 3×4 | Shared system split | A05 | A05 Enterprise Data Warehouse is shared (crit 4); NewCo needs a clone/partition, not a move. | Choose clone-and-trim vs. greenfield; fix cut-off date for data copy. | TBD |
| RSK-033 | High | 12 | 3×4 | Shared system split | A17 | A17 Procurement (Ariba) is shared (crit 4); NewCo needs a clone/partition, not a move. | Choose clone-and-trim vs. greenfield; fix cut-off date for data copy. | TBD |
| RSK-034 | High | 12 | 3×4 | Shared system split | A25 | A25 Master Data Management is shared (crit 4); NewCo needs a clone/partition, not a move. | Choose clone-and-trim vs. greenfield; fix cut-off date for data copy. | TBD |
| RSK-035 | High | 12 | 3×4 | Single point of failure | A25 | A25 Master Data Management is a direct dependency of 7 in-scope assets. | Separate early, stand up with redundancy, and freeze interface changes during dependent waves. | TBD |
| RSK-036 | High | 12 | 4×3 | TSA gap | A29,A30 | T08 Legacy order & billing run: planned exit 2027-10-18 is 3.3 months after TSA term end 2027-07-11. | Negotiate extension option now (cost ≈ 99.0 kEUR) or pull supported waves forward. | TBD |
| RSK-037 | Medium | 9 | 3×3 | End of life | A29 | A29 Legacy Order Management reaches end of life in 2027; migrating a sunset system doubles effort. | Decide migrate-vs-retire early; avoid investing in a NewCo clone of a retiring system. | TBD |
| RSK-038 | Medium | 9 | 3×3 | End of life | A30 | A30 Legacy Billing reaches end of life in 2027; migrating a sunset system doubles effort. | Decide migrate-vs-retire early; avoid investing in a NewCo clone of a retiring system. | TBD |
