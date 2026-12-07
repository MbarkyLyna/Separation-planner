"""Evaluate a generated plan against a reference plan."""
from __future__ import annotations
import itertools, yaml, networkx as nx
from scipy.stats import kendalltau, spearmanr

def _tau(a, b):
    if len(set(a)) < 2 or len(set(b)) < 2: return None
    t = kendalltau(a, b, variant="b").statistic
    return None if t != t else round(float(t), 4)

def evaluate(res, reference_path):
    with open(reference_path, encoding="utf-8") as fh: ref = yaml.safe_load(fh)
    G, S, seq = res["G"], res["S"], res["seq"]
    ex_wave = {a: int(w) for w, apps in ref["waves"].items() for a in apps}
    apps_in = sorted(n for n in S if G.nodes[n]["kind"] == "application")
    eng_wave = {a: seq["wave_of"][a] for a in apps_in}
    missing = sorted(set(apps_in) - set(ex_wave)); extra = sorted(set(ex_wave) - set(apps_in))
    common = [a for a in apps_in if a in ex_wave]
    out = {"n_apps_compared": len(common), "apps_missing_in_reference": missing, "apps_not_in_scope": extra}
    # 1 constraint violations of the expert plan on app->app dependency edges (strict order unless same SCC)
    comp = seq["comp_of"]; v = []
    for u, w, _ in S.edges(data=True):
        if u in ex_wave and w in ex_wave and G.nodes[u]["kind"] == G.nodes[w]["kind"] == "application":
            same = comp[u] == comp[w]
            if (same and ex_wave[u] != ex_wave[w]) or (not same and not ex_wave[w] < ex_wave[u]):
                v.append({"asset": u, "depends_on": w, "expert_wave": ex_wave[u], "dependency_expert_wave": ex_wave[w]})
    out["expert_constraint_violations"] = v
    out["engine_constraint_violations"] = len(res["violations"])
    # 2 rank agreement on application waves
    e = [eng_wave[a] for a in common]; x = [ex_wave[a] for a in common]
    out["kendall_tau_b_waves"] = _tau(e, x); out["spearman_waves"] = round(float(spearmanr(e, x).statistic), 4)
    # 3 pairwise ordering fidelity on dependency-implied pairs (transitive, app-level)
    cs = set(common); pairs = []
    for a in common:                                    # one BFS per node instead of one has_path per ordered pair
        pairs += [(a, b) for b in nx.descendants(S, a) if b in cs and comp[a] != comp[b]]
    agree = sum(ex_wave[b] < ex_wave[a] for a, b in pairs)
    out["dependency_pairs"] = len(pairs); out["expert_respects_dependency_pairs"] = round(agree / len(pairs), 4) if pairs else None
    # 4 same-wave / earlier-or-later bias
    out["engine_earlier_than_expert"] = sum(eng_wave[a] < ex_wave[a] for a in common)  # not comparable in absolute terms (engine waves include infra)
    # relative position: compare dense rank of engine app waves with expert waves
    dense = {w: i + 1 for i, w in enumerate(sorted(set(eng_wave.values())))}
    out["engine_app_wave_count"] = len(dense); out["expert_wave_count"] = len(set(ex_wave.values()))
    out["exact_dense_wave_match"] = round(sum(dense[eng_wave[a]] == ex_wave[a] for a in common) / len(common), 4)
    out["mean_abs_wave_diff_dense"] = round(sum(abs(dense[eng_wave[a]] - ex_wave[a]) for a in common) / len(common), 3)
    # 5 SCC recovery
    es = {frozenset(c) for c in seq["sccs"]}; xs = {frozenset(c) for c in ref["sccs"]}
    tp = len(es & xs); pr = tp / len(es) if es else 1.0; rc = tp / len(xs) if xs else 1.0
    out["scc"] = {"precision": round(pr, 3), "recall": round(rc, 3), "f1": round(2*pr*rc/(pr+rc), 3) if pr+rc else 0.0}
    # 6 TSA exit order
    tier = {t: int(k) for k, ts in ref["tsa_exit_tiers"].items() for t in ts}
    rows = [r for r in res["tsa"]["rows"] if r["tsa_id"] in tier and r["exit_date"]]
    out["tsa_exit_kendall_tau_b"] = _tau([r["exit_date"].toordinal() for r in rows], [tier[r["tsa_id"]] for r in rows])
    # 7 top risk assets recall@10
    rank = [a for a, _ in res["asset_ranking"]]
    for k in (5, 10):
        top = rank[:k]; out[f"risk_recall@{k}"] = round(len(set(top) & set(ref["top_risk_assets"])) / len(ref["top_risk_assets"]), 3)
    out["engine_top10_risk_assets"] = rank[:10]; out["reference_top_risk_assets"] = ref["top_risk_assets"]
    return out

def to_markdown(m):
    L = ["# Evaluation against reference plan", "",
         f"- Applications compared: **{m['n_apps_compared']}** (missing in reference: {m['apps_missing_in_reference']})",
         f"- Engine constraint violations: **{m['engine_constraint_violations']}** · reference-plan violations: **{len(m['expert_constraint_violations'])}**"]
    for v in m["expert_constraint_violations"]: L.append(f"  - reference puts {v['asset']} (wave {v['expert_wave']}) not after its dependency {v['depends_on']} (wave {v['dependency_expert_wave']})")
    L += [f"- Kendall τ-b (application waves): **{m['kendall_tau_b_waves']}** · Spearman ρ: **{m['spearman_waves']}**",
          f"- Reference respects {m['expert_respects_dependency_pairs']:.1%} of {m['dependency_pairs']} dependency-implied pairs",
          f"- Exact wave match after dense re-ranking: **{m['exact_dense_wave_match']:.1%}** (mean |Δwave| {m['mean_abs_wave_diff_dense']}); app waves engine {m['engine_app_wave_count']} vs reference {m['expert_wave_count']}",
          f"- SCC recovery P/R/F1: {m['scc']['precision']}/{m['scc']['recall']}/{m['scc']['f1']}",
          f"- TSA exit-order Kendall τ-b: **{m['tsa_exit_kendall_tau_b']}**",
          f"- Top-risk-asset recall@5 / @10: {m['risk_recall@5']} / {m['risk_recall@10']}",
          f"- Engine top-10 risk assets: {m['engine_top10_risk_assets']}", f"- Reference top-10: {m['reference_top_risk_assets']}"]
    return "\n".join(L) + "\n"
