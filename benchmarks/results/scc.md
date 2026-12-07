| graph | nodes | edges | algorithm | median ms | #SCC | all algorithms agree |
|---|---|---|---|---|---|---|
| REAL installed-packages | 130 | 173 | networkx.strongly_connected_components | 0.1 | 130 | True |
| REAL installed-packages | 130 | 173 | networkx.kosaraju | 0.17 | 130 | True |
| REAL installed-packages | 130 | 173 | own iterative Tarjan | 0.17 | 130 | True |
| REAL stdlib imports | 513 | 2061 | networkx.strongly_connected_components | 0.58 | 289 | True |
| REAL stdlib imports | 513 | 2061 | networkx.kosaraju | 0.79 | 289 | True |
| REAL stdlib imports | 513 | 2061 | own iterative Tarjan | 1.02 | 289 | True |
| SYNTHETIC 10k | 10000 | 30164 | networkx.strongly_connected_components | 12.93 | 7914 | True |
| SYNTHETIC 10k | 10000 | 30164 | networkx.kosaraju | 30.56 | 7914 | True |
| SYNTHETIC 10k | 10000 | 30164 | own iterative Tarjan | 27.78 | 7914 | True |
| SYNTHETIC 100k | 100000 | 301954 | networkx.strongly_connected_components | 435.61 | 78820 | True |
| SYNTHETIC 100k | 100000 | 301954 | networkx.kosaraju | 542.08 | 78820 | True |
| SYNTHETIC 100k | 100000 | 301954 | own iterative Tarjan | 503.58 | 78820 | True |
