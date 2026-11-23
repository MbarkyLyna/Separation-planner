"""REAL-DATA validation of the sequencing engine on a real dependency graph: the Python distributions installed in the
build environment (importlib.metadata, 'Requires-Dist'). Nothing is simulated. Edge u -> v means u depends on v, exactly the
semantics of the portfolio graph.  Usage: python benchmarks/real_pypi_graph.py [--live]   (--live re-snapshots the current environment)"""
import argparse, json, pathlib, platform, re, sys, time, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import networkx as nx
from separation_planner.engine import layers, sequence, check_constraints

SNAP = ROOT / "data/real/pypi_installed_graph_snapshot.json"
def norm(n): return re.sub(r"[-_.]+", "-", n).lower()

def snapshot():
    from importlib import metadata
    nodes, edges, skipped = {}, set(), 0
    dists = {norm(d.metadata["Name"]): d for d in metadata.distributions() if d.metadata["Name"]}
    for n, d in dists.items(): nodes[n] = d.version
    for n, d in dists.items():
        for req in d.requires or []:
            if "extra ==" in req or "extra==" in req: continue            # optional extras are not installed dependencies
            m = re.match(r"[A-Za-z0-9][A-Za-z0-9._-]*", req)
            if not m: continue
            dep = norm(m.group(0))
            if dep in nodes and dep != n: edges.add((n, dep))
            elif dep not in nodes: skipped += 1
    return {"created": dt.datetime.now().isoformat(timespec="seconds"), "python": platform.python_version(), "platform": platform.platform(),
            "source": "importlib.metadata over the installed distributions (non-extra Requires-Dist, installed targets only)",
            "nodes": nodes, "edges": sorted(edges), "uninstalled_requirements_skipped": skipped}

def load_graph(snap):
    G = nx.DiGraph(); G.add_nodes_from(snap["nodes"]); G.add_edges_from(map(tuple, snap["edges"])); return G

def main(live=False):
    if live or not SNAP.exists(): SNAP.write_text(json.dumps(snapshot(), indent=0)); print("snapshot written", SNAP)
    snap = json.loads(SNAP.read_text()); G = load_graph(snap)
    t0 = time.perf_counter(); res = sequence(G); dt_seq = time.perf_counter() - t0
    viol = check_constraints(G, res["wave_of"], res["comp_of"])
    # independent oracle: Kahn generations of the reversed condensation (providers first) == longest-path layers
    C = nx.condensation(G); comp = C.graph["mapping"]
    gen = {}
    for i, g in enumerate(nx.topological_generations(C.reverse(copy=False))):
        for c in g: gen[c] = i
    lay, _, _ = layers(G)
    oracle_agree = all(gen[comp[n]] == lay[n] for n in G)
    indeg = sorted(G.in_degree(), key=lambda x: -x[1])[:10]
    sccs = sorted((c for c in nx.strongly_connected_components(G) if len(c) > 1), key=len, reverse=True)
    # longest dependency chain as a sanity artefact
    path = nx.dag_longest_path(C.reverse(copy=False)) if C.number_of_nodes() else []
    out = {"snapshot_created": snap["created"], "python": snap["python"], "nodes": G.number_of_nodes(), "edges": G.number_of_edges(),
           "uninstalled_requirements_skipped": snap["uninstalled_requirements_skipped"],
           "scc_nontrivial": [sorted(c) for c in sccs], "waves": len(res["waves"]), "wave_sizes": [len(w["members"]) for w in res["waves"]],
           "constraint_violations": len(viol), "independent_oracle_layers_agree": oracle_agree, "sequencing_seconds": round(dt_seq, 4),
           "most_depended_on": indeg, "longest_chain_len": len(path)}
    (ROOT / "benchmarks/results/real_pypi_graph.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1)[:1800]); return out
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("--live", action="store_true"); main(ap.parse_args().live)
