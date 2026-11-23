"""REAL-DATA validation #2 (cyclic): the import graph of the Python standard library, parsed from the actual source files
with `ast`. Real cycles exist (e.g. os <-> posixpath, typing <-> collections.abc patterns). Edge u -> v: module u imports v."""
import ast, json, pathlib, sys, sysconfig, time, platform
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / "src"))
import networkx as nx
from separation_planner.engine import sequence, check_constraints, layers
SNAP = ROOT / "data/real/stdlib_import_graph_snapshot.json"

def snapshot():
    lib = pathlib.Path(sysconfig.get_paths()["stdlib"]); mods = {}
    for f in lib.rglob("*.py"):
        rel = f.relative_to(lib)
        if any(p in ("site-packages", "test", "tests", "idlelib", "turtledemo", "lib2to3", "__pycache__", "ensurepip", "config-3.12-x86_64-linux-gnu") for p in rel.parts): continue
        parts = list(rel.with_suffix("").parts); parts = parts[:-1] if parts[-1] == "__init__" else parts
        if parts: mods[".".join(parts)] = f
    edges = set()
    for name, f in mods.items():
        try: tree = ast.parse(f.read_text(encoding="utf-8", errors="replace"))
        except SyntaxError: continue
        pkg = name if f.name == "__init__.py" else name.rpartition(".")[0]
        for node in ast.walk(tree):
            tgts = []
            if isinstance(node, ast.Import): tgts = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    up = pkg.split(".") if pkg else []; up = up[: len(up) - (node.level - 1)] if node.level > 1 else up
                    base = ".".join(up + ([base] if base else []))
                tgts = [base] + [f"{base}.{a.name}" for a in node.names]
            for t in tgts:
                while t and t not in mods: t = t.rpartition(".")[0]          # longest existing module prefix
                if t and t != name: edges.add((name, t))
    return {"python": platform.python_version(), "source": f"ast import graph of {lib}", "nodes": sorted(mods), "edges": sorted(edges)}

def main(live=False):
    if live or not SNAP.exists(): SNAP.write_text(json.dumps(snapshot())); print("snapshot written")
    s = json.loads(SNAP.read_text()); G = nx.DiGraph(); G.add_nodes_from(s["nodes"]); G.add_edges_from(map(tuple, s["edges"]))
    t0 = time.perf_counter(); res = sequence(G); dt = time.perf_counter() - t0
    viol = check_constraints(G, res["wave_of"], res["comp_of"])
    C = nx.condensation(G); comp = C.graph["mapping"]; gen = {}
    for i, g in enumerate(nx.topological_generations(C.reverse(copy=False))):
        for c in g: gen[c] = i
    lay, _, _ = layers(G)
    big = sorted(res["sccs"], key=len, reverse=True)
    out = {"python": s["python"], "nodes": G.number_of_nodes(), "edges": G.number_of_edges(), "nontrivial_sccs": len(big), "largest_scc_size": len(big[0]) if big else 0,
           "largest_scc_members": big[0][:25] if big else [], "waves": len(res["waves"]), "constraint_violations": len(viol),
           "independent_oracle_layers_agree": all(gen[comp[n]] == lay[n] for n in G), "sequencing_seconds": round(dt, 4)}
    (ROOT / "benchmarks/results/real_stdlib_import_graph.json").write_text(json.dumps(out, indent=1)); print(json.dumps(out, indent=1)); return out
if __name__ == "__main__":
    main("--live" in sys.argv)
