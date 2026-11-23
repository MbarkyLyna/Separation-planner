"""Benchmark SCC implementations before choosing one for the engine: correctness (identical partitions) and speed on
two REAL graphs (installed-package deps, stdlib imports) and SYNTHETIC scale graphs (clearly labelled)."""
import json, pathlib, random, sys, time, statistics
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import networkx as nx

def tarjan_iter(adj):
    index, low, onst, st, out, idx = {}, {}, set(), [], [], 0
    for root in adj:
        if root in index: continue
        work = [(root, iter(adj[root]))]; index[root] = low[root] = idx; idx += 1; st.append(root); onst.add(root)
        while work:
            v, it = work[-1]
            for w in it:
                if w not in index:
                    index[w] = low[w] = idx; idx += 1; st.append(w); onst.add(w); work.append((w, iter(adj[w]))); break
                elif w in onst: low[v] = min(low[v], index[w])
            else:
                work.pop()
                if work: low[work[-1][0]] = min(low[work[-1][0]], low[v])
                if low[v] == index[v]:
                    comp = []
                    while True:
                        w = st.pop(); onst.discard(w); comp.append(w)
                        if w == v: break
                    out.append(frozenset(comp))
    return out

ALGS = {"networkx.strongly_connected_components": lambda G: [frozenset(c) for c in nx.strongly_connected_components(G)],
        "networkx.kosaraju": lambda G: [frozenset(c) for c in nx.kosaraju_strongly_connected_components(G)],
        "own iterative Tarjan": lambda G: tarjan_iter({n: list(G.successors(n)) for n in G})}

def real(name):
    s = json.loads((ROOT / f"data/real/{name}_snapshot.json").read_text()); G = nx.DiGraph()
    G.add_nodes_from(s["nodes"]); G.add_edges_from(map(tuple, s["edges"])); return G

def synth(n, seed=0):
    r = random.Random(seed); G = nx.DiGraph(); G.add_nodes_from(range(n))
    for u in range(n):                                  # sparse DAG-ish backbone (edges to lower ids) + planted back-edges
        for _ in range(3):
            if u: G.add_edge(u, r.randrange(0, u))
    for _ in range(n // 50): u = r.randrange(1, n); G.add_edge(r.randrange(0, u), u)    # back edges -> cycles
    return G

def main():
    graphs = {"REAL installed-packages": real("pypi_installed_graph"), "REAL stdlib imports": real("stdlib_import_graph"),
              "SYNTHETIC 10k": synth(10_000), "SYNTHETIC 100k": synth(100_000)}
    rows, ref = [], {}
    for gname, G in graphs.items():
        parts = {}
        for an, fn in ALGS.items():
            ts = []
            for _ in range(5): t = time.perf_counter(); out = fn(G); ts.append(time.perf_counter() - t)
            parts[an] = {frozenset(c) for c in out}
            rows.append({"graph": gname, "nodes": G.number_of_nodes(), "edges": G.number_of_edges(), "algorithm": an, "median_ms": round(statistics.median(ts) * 1000, 2),
                         "n_sccs": len(out)})
        agree = len({frozenset(v) for v in parts.values()}) == 1
        for r in rows:
            if r["graph"] == gname: r["partitions_identical_across_algorithms"] = agree
    (ROOT / "benchmarks/results/scc.json").write_text(json.dumps(rows, indent=1))
    L = ["| graph | nodes | edges | algorithm | median ms | #SCC | all algorithms agree |", "|---|---|---|---|---|---|---|"]
    L += [f"| {r['graph']} | {r['nodes']} | {r['edges']} | {r['algorithm']} | {r['median_ms']} | {r['n_sccs']} | {r['partitions_identical_across_algorithms']} |" for r in rows]
    (ROOT / "benchmarks/results/scc.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
if __name__ == "__main__": main()
