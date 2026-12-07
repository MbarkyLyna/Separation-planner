> ⚠ **DATA PROVENANCE: DEMO / FICTIONAL data.** Fictional 30-application portfolio used for demonstration and automated tests. It is not client data. Do not present as a client plan.

# Cutover Runbook (DRAFT): Demonstration portfolio

> DRAFT generated from the dependency model. Every step requires validation by the asset owner. Timings are placeholders.

## Global rules
- A wave starts only when **all** dependency waves are signed off (hypercare complete).
- Go/No-Go at T-5 days, T-1 day and T-0; any critical (crit 5) asset failing smoke test triggers rollback of its wave.
- Change freeze on every interface listed for the wave from T-10 days.

## Wave 1 · cutover target 2027-02-22

**Prerequisites:** waves < 1 signed off; none (foundation wave).

**Timeline:** T-10d freeze interfaces · T-5d Go/No-Go #1 · T-1d dress rehearsal result review · T-0 cutover · T+1d..T+4w hypercare.

### I03 Plant OT Network  _(infrastructure, scope carve, crit 4)_
1. Provision NewCo landing zone / capacity and network routes
2. Replicate configuration; validate connectivity from dependent assets
3. Cut routing/DNS over; keep ParentCo path in standby for rollback window

### I05 WAN / SD-WAN  _(infrastructure, scope shared, crit 4)_
1. Provision NewCo landing zone / capacity and network routes
2. Replicate configuration; validate connectivity from dependent assets
3. Cut routing/DNS over; keep ParentCo path in standby for rollback window

**Rollback for wave 1:** restore ParentCo routing/connection strings for every asset in this wave in reverse order; consumers in later waves are not started until this wave is stable.

## Wave 2 · cutover target 2027-04-05

**Prerequisites:** waves < 2 signed off; direct dependencies: I03, I05.

**Timeline:** T-10d freeze interfaces · T-5d Go/No-Go #1 · T-1d dress rehearsal result review · T-0 cutover · T+1d..T+4w hypercare.

### I01 DC Frankfurt VMware Cluster  _(infrastructure, scope shared, crit 4)_
1. Provision NewCo landing zone / capacity and network routes
2. Replicate configuration; validate connectivity from dependent assets
3. Cut routing/DNS over; keep ParentCo path in standby for rollback window

### I02 Azure Landing Zone  _(infrastructure, scope shared, crit 4)_
1. Provision NewCo landing zone / capacity and network routes
2. Replicate configuration; validate connectivity from dependent assets
3. Cut routing/DNS over; keep ParentCo path in standby for rollback window

### I04 HANA Appliance  _(infrastructure, scope shared, crit 4)_
1. Provision NewCo landing zone / capacity and network routes
2. Replicate configuration; validate connectivity from dependent assets
3. Cut routing/DNS over; keep ParentCo path in standby for rollback window

### D04 MES Historian  _(datastore, scope carve, crit 5)_
1. Announce write freeze window to all consuming applications
2. Run final delta copy; reconcile row counts and checksums (sign-off by data owner)
3. Switch connection strings; keep source read-only for the rollback window
   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.

**Rollback for wave 2:** restore ParentCo routing/connection strings for every asset in this wave in reverse order; consumers in later waves are not started until this wave is stable.

## Wave 3 · cutover target 2027-05-17

**Prerequisites:** waves < 3 signed off; direct dependencies: I01, I02, I04.

**Timeline:** T-10d freeze interfaces · T-5d Go/No-Go #1 · T-1d dress rehearsal result review · T-0 cutover · T+1d..T+4w hypercare.

### I06 Backup & DR Platform  _(infrastructure, scope shared, crit 4)_
1. Provision NewCo landing zone / capacity and network routes
2. Replicate configuration; validate connectivity from dependent assets
3. Cut routing/DNS over; keep ParentCo path in standby for rollback window

### D01 ERP Database  _(datastore, scope shared, crit 5)_
1. Announce write freeze window to all consuming applications
2. Run final delta copy; reconcile row counts and checksums (sign-off by data owner)
3. Switch connection strings; keep source read-only for the rollback window
   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.

### D02 CRM Data  _(datastore, scope carve, crit 4)_
1. Announce write freeze window to all consuming applications
2. Run final delta copy; reconcile row counts and checksums (sign-off by data owner)
3. Switch connection strings; keep source read-only for the rollback window

### D03 DWH Store  _(datastore, scope shared, crit 4)_
1. Announce write freeze window to all consuming applications
2. Run final delta copy; reconcile row counts and checksums (sign-off by data owner)
3. Switch connection strings; keep source read-only for the rollback window

### D05 PLM Vault  _(datastore, scope carve, crit 4)_
1. Announce write freeze window to all consuming applications
2. Run final delta copy; reconcile row counts and checksums (sign-off by data owner)
3. Switch connection strings; keep source read-only for the rollback window

### D06 HR Master Data  _(datastore, scope shared, crit 5)_
1. Announce write freeze window to all consuming applications
2. Run final delta copy; reconcile row counts and checksums (sign-off by data owner)
3. Switch connection strings; keep source read-only for the rollback window
   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.

### D07 MDM Hub DB  _(datastore, scope shared, crit 4)_
1. Announce write freeze window to all consuming applications
2. Run final delta copy; reconcile row counts and checksums (sign-off by data owner)
3. Switch connection strings; keep source read-only for the rollback window

### D08 Document Repository  _(datastore, scope carve, crit 3)_
1. Announce write freeze window to all consuming applications
2. Run final delta copy; reconcile row counts and checksums (sign-off by data owner)
3. Switch connection strings; keep source read-only for the rollback window

### D09 Order Database  _(datastore, scope carve, crit 3)_
1. Announce write freeze window to all consuming applications
2. Run final delta copy; reconcile row counts and checksums (sign-off by data owner)
3. Switch connection strings; keep source read-only for the rollback window

### D10 Customer Master  _(datastore, scope shared, crit 4)_
1. Announce write freeze window to all consuming applications
2. Run final delta copy; reconcile row counts and checksums (sign-off by data owner)
3. Switch connection strings; keep source read-only for the rollback window

### A19 Identity Provider / AD  _(application, scope shared, crit 5)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): none
   - Consumers to notify: A02, A03, A11, A12, A17, A20, A21, A22, A24, A26, A27
   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.

**Rollback for wave 3:** restore ParentCo routing/connection strings for every asset in this wave in reverse order; consumers in later waves are not started until this wave is stable.

## Wave 4 · cutover target 2027-06-28

**Prerequisites:** waves < 4 signed off; direct dependencies: A19, D06, D08, I01, I02.

**Timeline:** T-10d freeze interfaces · T-5d Go/No-Go #1 · T-1d dress rehearsal result review · T-0 cutover · T+1d..T+4w hypercare.

### A03 Workday HCM  _(application, scope shared, crit 5)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A19
   - Consumers to notify: A04, A05, A21, A24
   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.

### A20 Email & Collaboration  _(application, scope shared, crit 5)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A19
   - Consumers to notify: none
   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.

### A26 Integration Bus (ESB)  _(application, scope shared, crit 5)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A19
   - Consumers to notify: A01, A02, A07, A09, A11, A17, A18, A25
   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.

### A27 Document Management  _(application, scope carve, crit 3)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A19
   - Consumers to notify: A08, A23, A28

**Rollback for wave 4:** restore ParentCo routing/connection strings for every asset in this wave in reverse order; consumers in later waves are not started until this wave is stable.

## Wave 5 · cutover target 2027-08-09

**Prerequisites:** waves < 5 signed off; direct dependencies: A03, A19, A26, D01, D06, D07, D10, I01, I02, I04.

**⚠ Joint cutover groups (cannot be split):** A01+A25

**Timeline:** T-10d freeze interfaces · T-5d Go/No-Go #1 · T-1d dress rehearsal result review · T-0 cutover · T+1d..T+4w hypercare.

### A01 SAP S/4HANA ERP  _(application, scope shared, crit 5)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A25, A26
   - Consumers to notify: A04, A05, A06, A09, A10, A13, A15, A16, A17, A18, A25, A29, A30
   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.

### A21 ITSM (ServiceNow)  _(application, scope shared, crit 3)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A03, A19
   - Consumers to notify: none

### A24 EHS Safety  _(application, scope carve, crit 3)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A03, A19
   - Consumers to notify: none

### A25 Master Data Management  _(application, scope shared, crit 4)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A26
   - Consumers to notify: A01, A02, A07, A08, A09, A13, A29

**Rollback for wave 5:** restore ParentCo routing/connection strings for every asset in this wave in reverse order; consumers in later waves are not started until this wave is stable.

## Wave 6 · cutover target 2027-09-20

**Prerequisites:** waves < 6 signed off; direct dependencies: A01, A03, A19, A25, A26, A27, D02, D05, D06, D09, D10, I01, I02.

**⚠ Joint cutover groups (cannot be split):** A29+A30

**Timeline:** T-10d freeze interfaces · T-5d Go/No-Go #1 · T-1d dress rehearsal result review · T-0 cutover · T+1d..T+4w hypercare.

### A02 Salesforce CRM  _(application, scope carve, crit 4)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A19, A25, A26
   - Consumers to notify: A05, A12, A14

### A04 Payroll Engine  _(application, scope carve, crit 5)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A03, A15
   - Consumers to notify: none
   - Boundary: A04→A15 (retained: needs TSA/bridge)
   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.

### A08 PLM  _(application, scope carve, crit 4)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A25, A27
   - Consumers to notify: A07, A23

### A09 Warehouse Management  _(application, scope carve, crit 4)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A25, A26
   - Consumers to notify: A05, A10, A11

### A17 Procurement (Ariba)  _(application, scope shared, crit 4)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A19, A26
   - Consumers to notify: A18, A28

### A29 Legacy Order Management  _(application, scope carve, crit 3)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A25, A30
   - Consumers to notify: A12, A30

### A30 Legacy Billing  _(application, scope carve, crit 3)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A29
   - Consumers to notify: A29

**Rollback for wave 6:** restore ParentCo routing/connection strings for every asset in this wave in reverse order; consumers in later waves are not started until this wave is stable.

## Wave 7 · cutover target 2027-11-01

**Prerequisites:** waves < 7 signed off; direct dependencies: A01, A02, A08, A09, A17, A19, A25, A26, A27, A29, D02, D04, D07, D08, D09, D10, I01, I02, I03.

**⚠ Joint cutover groups (cannot be split):** A13+A14

**Timeline:** T-10d freeze interfaces · T-5d Go/No-Go #1 · T-1d dress rehearsal result review · T-0 cutover · T+1d..T+4w hypercare.

### A07 MES Plant Floor  _(application, scope carve, crit 5)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A08, A25, A26
   - Consumers to notify: A05, A23
   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.

### A10 Transport Management  _(application, scope carve, crit 3)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A09
   - Consumers to notify: none

### A12 Customer Portal  _(application, scope carve, crit 3)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A02, A19, A29
   - Consumers to notify: none

### A13 Pricing Engine  _(application, scope carve, crit 4)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A14, A25
   - Consumers to notify: A11, A14

### A14 CPQ  _(application, scope carve, crit 3)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A02, A13
   - Consumers to notify: A13

### A18 AP Automation  _(application, scope carve, crit 3)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A15, A17, A26
   - Consumers to notify: none
   - Boundary: A18→A15 (retained: needs TSA/bridge)

### A28 Contract Management  _(application, scope carve, crit 2)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A17, A27
   - Consumers to notify: none

**Rollback for wave 7:** restore ParentCo routing/connection strings for every asset in this wave in reverse order; consumers in later waves are not started until this wave is stable.

## Wave 8 · cutover target 2027-12-13

**Prerequisites:** waves < 8 signed off; direct dependencies: A01, A02, A03, A07, A08, A09, A13, A19, A26, A27, D01, D03, D04, D05, D08, D10, I01, I02.

**Timeline:** T-10d freeze interfaces · T-5d Go/No-Go #1 · T-1d dress rehearsal result review · T-0 cutover · T+1d..T+4w hypercare.

### A05 Enterprise Data Warehouse  _(application, scope shared, crit 4)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A02, A03, A07, A09
   - Consumers to notify: A06

### A11 E-commerce Portal  _(application, scope carve, crit 4)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A09, A13, A19, A26
   - Consumers to notify: none

### A23 Quality Management  _(application, scope carve, crit 4)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A07, A08, A27
   - Consumers to notify: none

**Rollback for wave 8:** restore ParentCo routing/connection strings for every asset in this wave in reverse order; consumers in later waves are not started until this wave is stable.

## Wave 9 · cutover target 2028-01-24

**Prerequisites:** waves < 9 signed off; direct dependencies: A01, A05, D03, I02.

**Timeline:** T-10d freeze interfaces · T-5d Go/No-Go #1 · T-1d dress rehearsal result review · T-0 cutover · T+1d..T+4w hypercare.

### A06 BI Reporting  _(application, scope carve, crit 3)_
1. Deploy/clone NewCo instance; apply entity-specific configuration and certificates
2. Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations
3. Run smoke + business-critical test set; obtain business-owner Go/No-Go
4. Decommission or restrict ParentCo-side access after hypercare
   - Interfaces to repoint (consumes from): A01, A05, A16
   - Consumers to notify: none
   - Boundary: A06→A16 (retained: needs TSA/bridge)

**Rollback for wave 9:** restore ParentCo routing/connection strings for every asset in this wave in reverse order; consumers in later waves are not started until this wave is stable.

