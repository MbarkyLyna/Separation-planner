# Evaluation against hand-built reference plan

- Applications compared: **27** (missing in reference: [])
- Engine constraint violations: **0** · reference-plan violations: **1**
  - reference puts A21 (wave 2) not after its dependency A03 (wave 2)
- Kendall τ-b (application waves): **0.9002** · Spearman ρ: **0.9415**
- Reference respects 99.2% of 117 dependency-implied pairs
- Exact wave match after dense re-ranking: **81.5%** (mean |Δwave| 0.222); app waves engine 7 vs reference 7
- SCC recovery P/R/F1: 1.0/1.0/1.0
- TSA exit-order Kendall τ-b: **0.939**
- Top-risk-asset recall@5 / @10: 0.4 / 0.8
- Engine top-10 risk assets: ['A01', 'A25', 'A03', 'A19', 'A26', 'A13', 'A20', 'A04', 'A29', 'A30']
- Reference top-10: ['A01', 'A25', 'A19', 'A26', 'A07', 'A04', 'A08', 'A20', 'A29', 'A13']
