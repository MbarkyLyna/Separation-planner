| dataset | group | matcher | tables | col F1 | unresolved labels | e2e plan identical (zero-shot) | identical after resolving labels* |
|---|---|---|---|---|---|---|---|
| en/standard | dev | M0_exact | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| en/standard | dev | M1_lexicon | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| en/standard | dev | M2_fuzzy | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| en/standard | dev | M3_full | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| de/standard | dev | M0_exact | 0.0 | 0 | 0 | ❌ (0.0) | ❌ |
| de/standard | dev | M1_lexicon | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| de/standard | dev | M2_fuzzy | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| de/standard | dev | M3_full | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| fr/standard | dev | M0_exact | 0.333 | 0.057 | 0 | ❌ (0.0) | ❌ |
| fr/standard | dev | M1_lexicon | 1.0 | 0.985 | 0 | ✅ (1.0) | ✅ |
| fr/standard | dev | M2_fuzzy | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| fr/standard | dev | M3_full | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| es/standard | dev | M0_exact | 0.167 | 0 | 0 | ❌ (0.0) | ❌ |
| es/standard | dev | M1_lexicon | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| es/standard | dev | M2_fuzzy | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| es/standard | dev | M3_full | 1.0 | 1.0 | 0 | ✅ (1.0) | ✅ |
| it/standard | held-out | M0_exact | 0.0 | 0 | 0 | ❌ (0.0) | ❌ |
| it/standard | held-out | M1_lexicon | 0.167 | 0.111 | 0 | ❌ (0.0) | ❌ |
| it/standard | held-out | M2_fuzzy | 1.0 | 0.828 | 2 | ❌ (0.023) | ❌ |
| it/standard | held-out | M3_full | 1.0 | 0.921 | 3 | ❌ (0.047) | ✅ |
| nl/standard | held-out | M0_exact | 0.0 | 0 | 0 | ❌ (0.0) | ❌ |
| nl/standard | held-out | M1_lexicon | 0.333 | 0.211 | 0 | ❌ (0.0) | ❌ |
| nl/standard | held-out | M2_fuzzy | 1.0 | 0.64 | 0 | ❌ (0.0) | ❌ |
| nl/standard | held-out | M3_full | 1.0 | 0.721 | 8 | ❌ (0.0) | ❌ |
| it/adjacency | held-out | M0_exact | 0.0 | 0 | 0 | ❌ (0.0) | ❌ |
| it/adjacency | held-out | M1_lexicon | 0.2 | 0.121 | 0 | ❌ (0.0) | ❌ |
| it/adjacency | held-out | M2_fuzzy | 1.0 | 0.784 | 2 | ❌ (0.023) | ❌ |
| it/adjacency | held-out | M3_full | 1.0 | 0.912 | 3 | ❌ (0.047) | ✅ |
| nl/adjacency | held-out | M0_exact | 0.0 | 0 | 0 | ❌ (0.0) | ❌ |
| nl/adjacency | held-out | M1_lexicon | 0.2 | 0.121 | 0 | ❌ (0.0) | ❌ |
| nl/adjacency | held-out | M2_fuzzy | 1.0 | 0.622 | 0 | ❌ (0.0) | ❌ |
| nl/adjacency | held-out | M3_full | 1.0 | 0.821 | 6 | ❌ (0.0) | ✅ |

| matcher | dev col F1 | held-out col F1 | dev zero-shot identical | held-out zero-shot identical | held-out identical after resolving labels* |
|---|---|---|---|---|---|
| M0_exact | 0.264 | 0.000 | 1/4 | 0/4 | 0/4 |
| M1_lexicon | 0.996 | 0.141 | 4/4 | 0/4 | 0/4 |
| M2_fuzzy | 1.000 | 0.719 | 4/4 | 0/4 | 0/4 |
| M3_full | 1.000 | 0.844 | 4/4 | 0/4 | 3/4 |

*oracle-supplied enum labels (what an agent/human would provide through `set_enum_mapping`)
