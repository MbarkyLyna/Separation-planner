"""Dependency graph + sequencing engine.
Edge u -> v means 'u DEPENDS ON v'. Cycles are collapsed (strongly connected components); waves are
longest-path topological layers of the condensation DAG, so every dependency lands in a strictly earlier
wave unless both ends belong to the same SCC (which then cuts over as one unit)."""
from __future__ import annotations
import networkx as nx

INSCOPE = {"carve", "shared"}

def build_graph(p) -> nx.DiGraph:
    T = p.tables; G = nx.DiGraph()
    for a in T["applications"]:
        G.add_node(a["app_id"], kind="application", name=a.get("name"), scope=a.get("scope"),
                   criticality=a.get("criticality") or 3, eol_year=a.get("eol_year"), domain=a.get("domain"))
    for i in T["infrastructure"]:
        G.add_node(i["infra_id"], kind="infrastructure", name=i.get("name"), scope=i.get("scope"), criticality=4, type=i.get("type"))
    owner = {a["app_id"]: a for a in T["applications"]}
    for d in T["datastores"]:
        oa = owner.get(d.get("owner")) or {}
        G.add_node(d["ds_id"], kind="datastore", name=d.get("name"), scope=oa.get("scope") or "shared",
                   criticality=oa.get("criticality") or 3,
                   classification=d.get("classification"), owner=d.get("owner"))
    def edge(u, v, et):
        if u in G and v in G and u != v:
            if G.has_edge(u, v): G[u][v]["types"].add(et)
            else: G.add_edge(u, v, types={et})
    for f in T["interfaces"]: edge(f["consumer"], f["provider"], "interface")
    for a in T["applications"]:
        if a.get("hosting"): edge(a["app_id"], a["hosting"], "hosting")
    for d in T["datastores"]:
        if d.get("owner"): edge(d["owner"], d["ds_id"], "data")
        for u in d.get("users") or []: edge(u, d["ds_id"], "data")
        if d.get("hosted_on"): edge(d["ds_id"], d["hosted_on"], "hosting")
    for i in T["infrastructure"]:
        for dep in i.get("depends_on") or []: edge(i["infra_id"], dep, "infra")
    return G

def scoped(G):
    keep = [n for n, d in G.nodes(data=True) if d.get("scope") in INSCOPE]
    return G.subgraph(keep).copy()

def sccs(G):
    return [sorted(c) for c in nx.strongly_connected_components(G)]

def layers(G):
    """returns (layer_of_node, comp_of_node, components). Layer 0 = no in-scope dependencies."""
    comps = [frozenset(c) for c in nx.strongly_connected_components(G)]
    comp_of = {n: i for i, c in enumerate(comps) for n in c}
    C = nx.condensation(G, scc=[set(c) for c in comps])
    lay = {}
    for c in reversed(list(nx.topological_sort(C))):          # dependencies first
        lay[c] = 1 + max((lay[s] for s in C.successors(c)), default=-1)
    return {n: lay[comp_of[n]] for n in G}, comp_of, comps

def sequence(G, max_per_wave: int | None = None):
    lay, comp_of, comps = layers(G)
    waves, wave_of = [], {}
    by_layer = {}
    for ci, c in enumerate(comps): by_layer.setdefault(lay[next(iter(c))], []).append(ci)
    for L in sorted(by_layer):
        chunks, cur, size = [], [], 0
        for ci in sorted(by_layer[L], key=lambda ci: sorted(comps[ci])):
            sz = len(comps[ci])
            if max_per_wave and cur and size + sz > max_per_wave: chunks.append(cur); cur, size = [], 0
            cur.append(ci); size += sz
        if cur: chunks.append(cur)
        for ch in chunks:
            members = sorted(n for ci in ch for n in comps[ci])
            w = len(waves) + 1
            waves.append({"wave": w, "layer": L, "members": members,
                          "clusters": [sorted(comps[ci]) for ci in ch if len(comps[ci]) > 1]})
            for n in members: wave_of[n] = w
    return {"waves": waves, "wave_of": wave_of, "comp_of": comp_of,
            "sccs": [sorted(c) for c in comps if len(c) > 1]}

def check_constraints(G, wave_of, comp_of=None, max_per_wave=None):
    """Independent verifier: every dependency must be in an earlier wave, or in the same SCC and same wave."""
    comp_of = comp_of or {n: i for i, c in enumerate(nx.strongly_connected_components(G)) for n in c}
    v = []
    for u, w, _ in G.edges(data=True):
        if u not in wave_of or w not in wave_of: continue       # reported below as UNSCHEDULED
        if comp_of[u] == comp_of[w]:
            if wave_of[u] != wave_of[w]: v.append({"type": "SCC_SPLIT", "from": u, "to": w})
        elif not wave_of[w] < wave_of[u]:
            v.append({"type": "ORDER", "asset": u, "depends_on": w, "wave": wave_of[u], "dependency_wave": wave_of[w]})
    if max_per_wave:
        members, comps = {}, {}
        for n, w in wave_of.items(): members[w] = members.get(w, 0) + 1; comps.setdefault(w, set()).add(comp_of[n])
        for w, c in sorted(members.items()):
            # a wave may exceed the cap only when it is one indivisible SCC; anything else is a real capacity breach
            if c > max_per_wave and len(comps[w]) > 1: v.append({"type": "CAPACITY", "wave": w, "size": c, "cap": max_per_wave})
    missing = [n for n in G if n not in wave_of]
    for n in missing: v.append({"type": "UNSCHEDULED", "asset": n})
    return v

def dependency_map(G, asset, direction="both", depth=None):
    if asset not in G: raise KeyError(asset)
    out = {"asset": asset, **{k: G.nodes[asset].get(k) for k in ("kind", "name", "scope")}}
    def walk(g, start):
        dist = nx.single_source_shortest_path_length(g, start, cutoff=depth)
        return [{"id": n, "distance": d, "kind": G.nodes[n].get("kind"), "name": G.nodes[n].get("name"),
                 "scope": G.nodes[n].get("scope")} for n, d in sorted(dist.items(), key=lambda x: (x[1], x[0])) if n != start]
    if direction in ("both", "upstream"): out["depends_on"] = walk(G, asset)               # what it needs
    if direction in ("both", "downstream"): out["depended_on_by"] = walk(G.reverse(copy=False), asset)  # what needs it
    out["direct_edges"] = {"depends_on": [{"id": v, "via": sorted(d["types"])} for _, v, d in G.out_edges(asset, data=True)],
                           "depended_on_by": [{"id": u, "via": sorted(d["types"])} for u, _, d in G.in_edges(asset, data=True)]}
    return out
