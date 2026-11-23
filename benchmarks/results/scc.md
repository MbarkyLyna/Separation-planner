| graph | nodes | edges | algorithm | median ms | #SCC | all algorithms agree |
|---|---|---|---|---|---|---|
| REAL installed-packages | 130 | 173 | networkx.strongly_connected_components | 0.11 | 130 | True |
| REAL installed-packages | 130 | 173 | networkx.kosaraju | 0.16 | 130 | True |
| REAL installed-packages | 130 | 173 | own iterative Tarjan | 0.15 | 130 | True |
| REAL stdlib imports | 513 | 2061 | networkx.strongly_connected_components | 0.52 | 289 | True |
| REAL stdlib imports | 513 | 2061 | networkx.kosaraju | 0.68 | 289 | True |
| REAL stdlib imports | 513 | 2061 | own iterative Tarjan | 0.79 | 289 | True |
| SYNTHETIC 10k | 10000 | 30164 | networkx.strongly_connected_components | 11.03 | 7914 | True |
| SYNTHETIC 10k | 10000 | 30164 | networkx.kosaraju | 21.28 | 7914 | True |
| SYNTHETIC 10k | 10000 | 30164 | own iterative Tarjan | 14.36 | 7914 | True |
| SYNTHETIC 100k | 100000 | 301954 | networkx.strongly_connected_components | 338.34 | 78820 | True |
| SYNTHETIC 100k | 100000 | 301954 | networkx.kosaraju | 547.64 | 78820 | True |
| SYNTHETIC 100k | 100000 | 301954 | own iterative Tarjan | 635.93 | 78820 | True |
