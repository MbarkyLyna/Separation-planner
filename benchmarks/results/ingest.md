| dataset | group | tables | col F1 | unresolved labels | outcome (strict, zero-shot) | identical after confirmation + label resolution* |
|---|---|---|---|---|---|---|
| en/standard | built-in lexicon (EN/DE/FR/ES) | 1.0 | 1.0 | 0 | identical | yes |
| de/standard | built-in lexicon (EN/DE/FR/ES) | 1.0 | 1.0 | 0 | identical | yes |
| fr/standard | built-in lexicon (EN/DE/FR/ES) | 1.0 | 1.0 | 0 | identical | yes |
| es/standard | built-in lexicon (EN/DE/FR/ES) | 1.0 | 1.0 | 0 | identical | yes |
| it/standard | outside lexicon (IT/NL) | 1.0 | 1.0 | 3 | blocked | yes |
| it/adjacency | outside lexicon (IT/NL) | 1.0 | 1.0 | 3 | blocked | yes |
| nl/standard | outside lexicon (IT/NL) | 1.0 | 1.0 | 6 | blocked | yes |
| nl/adjacency | outside lexicon (IT/NL) | 1.0 | 1.0 | 6 | blocked | yes |
| pt/standard | outside lexicon (PT/SV) | 1.0 | 1.0 | 6 | blocked | yes |
| pt/adjacency | outside lexicon (PT/SV) | 1.0 | 1.0 | 6 | blocked | yes |
| sv/standard | outside lexicon (PT/SV) | 1.0 | 1.0 | 5 | blocked | yes |
| sv/adjacency | outside lexicon (PT/SV) | 1.0 | 1.0 | 5 | blocked | yes |

| group | n | col F1 (mean) | tables acc | identical zero-shot | blocked (fail-closed) | silently wrong | identical after confirmation + resolution* |
|---|---|---|---|---|---|---|---|
| built-in lexicon (EN/DE/FR/ES) | 4 | 1.000 | 1.000 | 4/4 | 0/4 | 0/4 | 4/4 |
| outside lexicon (IT/NL) | 4 | 1.000 | 1.000 | 0/4 | 4/4 | 0/4 | 4/4 |
| outside lexicon (PT/SV) | 4 | 1.000 | 1.000 | 0/4 | 4/4 | 0/4 | 4/4 |

*reference enum labels, i.e. what a person or the LLM resolver supplies and a person confirms
