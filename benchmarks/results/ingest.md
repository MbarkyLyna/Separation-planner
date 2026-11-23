| dataset | group | matcher | tables | col F1 | unresolved labels | e2e plan identical (zero-shot outcome) | identical after resolving labels* |
|---|---|---|---|---|---|---|---|
| en/standard | dev | M0_exact | 1.0 | 1.0 | 0 | identical | ✅ |
| en/standard | dev | M1_lexicon | 1.0 | 1.0 | 0 | identical | ✅ |
| en/standard | dev | M2_fuzzy | 1.0 | 1.0 | 0 | identical | ✅ |
| en/standard | dev | M3_full | 1.0 | 1.0 | 0 | identical | ✅ |
| en/standard | dev | M4_structural | 1.0 | 1.0 | 0 | identical | ✅ |
| de/standard | dev | M0_exact | 0.0 | 0 | 0 | SILENT_WRONG | ❌ |
| de/standard | dev | M1_lexicon | 1.0 | 1.0 | 0 | identical | ✅ |
| de/standard | dev | M2_fuzzy | 1.0 | 1.0 | 0 | identical | ✅ |
| de/standard | dev | M3_full | 1.0 | 1.0 | 0 | identical | ✅ |
| de/standard | dev | M4_structural | 1.0 | 1.0 | 0 | identical | ✅ |
| fr/standard | dev | M0_exact | 0.333 | 0.057 | 0 | SILENT_WRONG | ❌ |
| fr/standard | dev | M1_lexicon | 1.0 | 0.985 | 0 | identical | ✅ |
| fr/standard | dev | M2_fuzzy | 1.0 | 1.0 | 0 | identical | ✅ |
| fr/standard | dev | M3_full | 1.0 | 1.0 | 0 | identical | ✅ |
| fr/standard | dev | M4_structural | 1.0 | 1.0 | 0 | identical | ✅ |
| es/standard | dev | M0_exact | 0.167 | 0 | 0 | SILENT_WRONG | ❌ |
| es/standard | dev | M1_lexicon | 1.0 | 1.0 | 0 | identical | ✅ |
| es/standard | dev | M2_fuzzy | 1.0 | 1.0 | 0 | identical | ✅ |
| es/standard | dev | M3_full | 1.0 | 1.0 | 0 | identical | ✅ |
| es/standard | dev | M4_structural | 1.0 | 1.0 | 0 | identical | ✅ |
| it/standard | tuning (IT/NL, seen after v1) | M0_exact | 0.0 | 0 | 0 | SILENT_WRONG | ❌ |
| it/standard | tuning (IT/NL, seen after v1) | M1_lexicon | 0.167 | 0.111 | 0 | SILENT_WRONG | ❌ |
| it/standard | tuning (IT/NL, seen after v1) | M2_fuzzy | 1.0 | 0.828 | 2 | blocked | ❌ |
| it/standard | tuning (IT/NL, seen after v1) | M3_full | 1.0 | 0.921 | 3 | blocked | ✅ |
| it/standard | tuning (IT/NL, seen after v1) | M4_structural | 1.0 | 1.0 | 3 | blocked | ✅ |
| it/adjacency | tuning (IT/NL, seen after v1) | M0_exact | 0.0 | 0 | 0 | SILENT_WRONG | ❌ |
| it/adjacency | tuning (IT/NL, seen after v1) | M1_lexicon | 0.2 | 0.121 | 0 | SILENT_WRONG | ❌ |
| it/adjacency | tuning (IT/NL, seen after v1) | M2_fuzzy | 1.0 | 0.784 | 2 | blocked | ❌ |
| it/adjacency | tuning (IT/NL, seen after v1) | M3_full | 1.0 | 0.912 | 3 | blocked | ✅ |
| it/adjacency | tuning (IT/NL, seen after v1) | M4_structural | 1.0 | 1.0 | 3 | blocked | ✅ |
| nl/standard | tuning (IT/NL, seen after v1) | M0_exact | 0.0 | 0 | 0 | SILENT_WRONG | ❌ |
| nl/standard | tuning (IT/NL, seen after v1) | M1_lexicon | 0.333 | 0.211 | 0 | SILENT_WRONG | ❌ |
| nl/standard | tuning (IT/NL, seen after v1) | M2_fuzzy | 1.0 | 0.64 | 0 | SILENT_WRONG | ❌ |
| nl/standard | tuning (IT/NL, seen after v1) | M3_full | 1.0 | 0.787 | 8 | blocked | ❌ |
| nl/standard | tuning (IT/NL, seen after v1) | M4_structural | 1.0 | 1.0 | 6 | blocked | ✅ |
| nl/adjacency | tuning (IT/NL, seen after v1) | M0_exact | 0.0 | 0 | 0 | SILENT_WRONG | ❌ |
| nl/adjacency | tuning (IT/NL, seen after v1) | M1_lexicon | 0.2 | 0.121 | 0 | SILENT_WRONG | ❌ |
| nl/adjacency | tuning (IT/NL, seen after v1) | M2_fuzzy | 1.0 | 0.622 | 0 | blocked | ❌ |
| nl/adjacency | tuning (IT/NL, seen after v1) | M3_full | 1.0 | 0.821 | 6 | blocked | ✅ |
| nl/adjacency | tuning (IT/NL, seen after v1) | M4_structural | 1.0 | 1.0 | 6 | blocked | ✅ |
| pt/standard | fresh held-out (PT/SV) | M0_exact | 0.167 | 0 | 0 | SILENT_WRONG | ❌ |
| pt/standard | fresh held-out (PT/SV) | M1_lexicon | 0.833 | 0.667 | 2 | SILENT_WRONG | ❌ |
| pt/standard | fresh held-out (PT/SV) | M2_fuzzy | 1.0 | 0.954 | 4 | blocked | ✅ |
| pt/standard | fresh held-out (PT/SV) | M3_full | 1.0 | 0.985 | 6 | blocked | ✅ |
| pt/standard | fresh held-out (PT/SV) | M4_structural | 1.0 | 1.0 | 6 | blocked | ✅ |
| pt/adjacency | fresh held-out (PT/SV) | M0_exact | 0.0 | 0 | 0 | SILENT_WRONG | ❌ |
| pt/adjacency | fresh held-out (PT/SV) | M1_lexicon | 0.8 | 0.652 | 2 | blocked | ❌ |
| pt/adjacency | fresh held-out (PT/SV) | M2_fuzzy | 1.0 | 0.949 | 4 | blocked | ✅ |
| pt/adjacency | fresh held-out (PT/SV) | M3_full | 1.0 | 0.984 | 6 | blocked | ✅ |
| pt/adjacency | fresh held-out (PT/SV) | M4_structural | 1.0 | 1.0 | 6 | blocked | ✅ |
| sv/standard | fresh held-out (PT/SV) | M0_exact | 0.0 | 0 | 0 | SILENT_WRONG | ❌ |
| sv/standard | fresh held-out (PT/SV) | M1_lexicon | 0.5 | 0.3 | 0 | SILENT_WRONG | ❌ |
| sv/standard | fresh held-out (PT/SV) | M2_fuzzy | 0.667 | 0.419 | 0 | SILENT_WRONG | ❌ |
| sv/standard | fresh held-out (PT/SV) | M3_full | 0.667 | 0.667 | 2 | blocked | ❌ |
| sv/standard | fresh held-out (PT/SV) | M4_structural | 1.0 | 1.0 | 5 | blocked | ✅ |
| sv/adjacency | fresh held-out (PT/SV) | M0_exact | 0.0 | 0 | 0 | SILENT_WRONG | ❌ |
| sv/adjacency | fresh held-out (PT/SV) | M1_lexicon | 0.4 | 0.229 | 0 | blocked | ❌ |
| sv/adjacency | fresh held-out (PT/SV) | M2_fuzzy | 0.6 | 0.368 | 0 | blocked | ❌ |
| sv/adjacency | fresh held-out (PT/SV) | M3_full | 0.6 | 0.545 | 4 | blocked | ❌ |
| sv/adjacency | fresh held-out (PT/SV) | M4_structural | 1.0 | 1.0 | 5 | blocked | ✅ |

| matcher | group | n | col F1 (mean) | tables acc | zero-shot identical | blocked (fail-closed) | SILENT WRONG | identical after resolving labels* |
|---|---|---|---|---|---|---|---|---|
| M0_exact | dev | 4 | 0.264 | 0.375 | 1/4 | 0/4 | 3/4 | 1/4 |
| M0_exact | fresh held-out (PT/SV) | 4 | 0.000 | 0.042 | 0/4 | 0/4 | 4/4 | 0/4 |
| M0_exact | tuning (IT/NL, seen after v1) | 4 | 0.000 | 0.000 | 0/4 | 0/4 | 4/4 | 0/4 |
| M1_lexicon | dev | 4 | 0.996 | 1.000 | 4/4 | 0/4 | 0/4 | 4/4 |
| M1_lexicon | fresh held-out (PT/SV) | 4 | 0.462 | 0.633 | 0/4 | 2/4 | 2/4 | 0/4 |
| M1_lexicon | tuning (IT/NL, seen after v1) | 4 | 0.141 | 0.225 | 0/4 | 0/4 | 4/4 | 0/4 |
| M2_fuzzy | dev | 4 | 1.000 | 1.000 | 4/4 | 0/4 | 0/4 | 4/4 |
| M2_fuzzy | fresh held-out (PT/SV) | 4 | 0.672 | 0.817 | 0/4 | 3/4 | 1/4 | 2/4 |
| M2_fuzzy | tuning (IT/NL, seen after v1) | 4 | 0.719 | 1.000 | 0/4 | 3/4 | 1/4 | 0/4 |
| M3_full | dev | 4 | 1.000 | 1.000 | 4/4 | 0/4 | 0/4 | 4/4 |
| M3_full | fresh held-out (PT/SV) | 4 | 0.795 | 0.817 | 0/4 | 4/4 | 0/4 | 2/4 |
| M3_full | tuning (IT/NL, seen after v1) | 4 | 0.860 | 1.000 | 0/4 | 4/4 | 0/4 | 3/4 |
| M4_structural | dev | 4 | 1.000 | 1.000 | 4/4 | 0/4 | 0/4 | 4/4 |
| M4_structural | fresh held-out (PT/SV) | 4 | 1.000 | 1.000 | 0/4 | 4/4 | 0/4 | 4/4 |
| M4_structural | tuning (IT/NL, seen after v1) | 4 | 1.000 | 1.000 | 0/4 | 4/4 | 0/4 | 4/4 |

*oracle-supplied enum labels (what an agent/human would provide through `set_enum_mapping`)
