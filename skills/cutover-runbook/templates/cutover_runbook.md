# Cutover Runbook (DRAFT): $title

> DRAFT generated from the dependency model. Every step requires validation by the asset owner. Timings are placeholders.

## Global rules
- A wave starts only when **all** dependency waves are signed off (hypercare complete).
- Go/No-Go at T-5 days, T-1 day and T-0; any critical (crit 5) asset failing smoke test triggers rollback of its wave.
- Change freeze on every interface listed for the wave from T-10 days.

$waves_runbook
