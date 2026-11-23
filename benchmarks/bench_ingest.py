"""Benchmark the ingestion matchers (exact -> lexicon -> fuzzy -> full) on in-distribution (dev: EN/DE/FR/ES) and
held-out (IT/NL, adjacency layout) variants. Reports table detection, column-mapping P/R/F1, unresolved enum labels,
end-to-end plan identity (zero-shot) and after resolving the unresolved labels (ORACLE labels: shows effort, not zero-shot skill)."""
import json, pathlib, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "benchmarks")]
from variants import make_variant, DEV, TUNE, FRESH
from separation_planner.ingest import load_portfolio, PRESETS
from separation_planner.pipeline import analyse, PortfolioNotReady

canon = load_portfolio(ROOT / "data/portfolio"); cres = analyse(canon)
C_WAVE, C_SCC = cres["seq"]["wave_of"], {tuple(c) for c in cres["seq"]["sccs"]}

def e2e(p):
    try:
        r = analyse(p)
    except PortfolioNotReady: return "blocked", False
    except Exception: return 0.0, False
    w = r["seq"]["wave_of"]; same = sum(w.get(n) == v for n, v in C_WAVE.items()) / len(C_WAVE)
    return same, (w == C_WAVE and {tuple(c) for c in r["seq"]["sccs"]} == C_SCC)

def run_one(d, truth, matcher):
    try: p = load_portfolio(d, matcher)
    except Exception as ex: return {"error": str(ex)[:80], "table_acc": 0, "col_f1": 0, "unresolved": 0, "e2e_node_acc": 0, "e2e_identical": False, "e2e_after_resolving_identical": False}
    rep = p.report; ta = rep["table_assignment"]
    tacc = sum(ta.get(t) == f for t, f in truth["tables"].items()) / len(truth["tables"])
    mapped = [(ta.get(c["table"]), c["source"], c["canonical"]) for c in rep["columns"]]
    correct = sum(truth["columns"].get((f, h)) == cn for f, h, cn in mapped)
    P = correct / len(mapped) if mapped else 0; R = correct / len(truth["columns"]); F = 2 * P * R / (P + R) if P + R else 0
    unres = sum(len(v) for v in rep["unresolved"].values())
    node_acc, ident = e2e(p)
    ov = {c: {l: truth["enum"][c][l] for l in labs if l in truth["enum"][c]} for c, labs in rep["unresolved"].items()}
    node2, ident2 = (node_acc, ident)
    outcome = "identical" if ident else ("blocked" if node_acc == "blocked" else "SILENT_WRONG")
    if unres:
        try: node2, ident2 = e2e(load_portfolio(d, matcher, ov))
        except Exception: node2, ident2 = 0.0, False
    return {"table_acc": round(tacc, 3), "col_P": round(P, 3), "col_R": round(R, 3), "col_f1": round(F, 3), "unresolved": unres,
            "outcome": outcome, "e2e_node_acc": node_acc if isinstance(node_acc, str) else round(node_acc, 3), "e2e_identical": ident, "e2e_after_resolving_identical": ident2,
            "weak_mappings": sum(1 for c in rep["columns"] if c["score"] < 0.5)}

def main():
    sets = [(l, "standard", "dev") for l in DEV] + [(l, lay, "tuning (IT/NL, seen after v1)") for l in TUNE for lay in ("standard", "adjacency")] \
         + [(l, lay, "fresh held-out (PT/SV)") for l in FRESH for lay in ("standard", "adjacency")]
    res = {}
    with tempfile.TemporaryDirectory() as tmp:
        for lang, layout, grp in sets:
            d = pathlib.Path(tmp) / f"{lang}_{layout}"; truth = make_variant(ROOT / "data/portfolio", d, lang, layout)
            res[f"{lang}/{layout}"] = {"group": grp, **{m: run_one(d, truth, m) for m in PRESETS}}
    (ROOT / "benchmarks/results/ingest.json").write_text(json.dumps(res, indent=1))
    L = ["| dataset | group | matcher | tables | col F1 | unresolved labels | e2e plan identical (zero-shot outcome) | identical after resolving labels* |", "|---|---|---|---|---|---|---|---|"]
    for k, v in res.items():
        for m in PRESETS: r = v[m]; L.append(f"| {k} | {v['group']} | {m} | {r['table_acc']} | {r['col_f1']} | {r['unresolved']} | {r['outcome']} | {'✅' if r['e2e_after_resolving_identical'] else '❌'} |")
    groups = sorted({v["group"] for v in res.values()}, key=lambda g: (not g.startswith("dev"), g))
    agg = ["", "| matcher | group | n | col F1 (mean) | tables acc | zero-shot identical | blocked (fail-closed) | SILENT WRONG | identical after resolving labels* |", "|---|---|---|---|---|---|---|---|---|"]
    for m in PRESETS:
        for g in groups:
            rs = [v[m] for v in res.values() if v["group"] == g]; n = len(rs)
            agg.append(f"| {m} | {g} | {n} | {sum(r['col_f1'] for r in rs)/n:.3f} | {sum(r['table_acc'] for r in rs)/n:.3f} | {sum(r['outcome']=='identical' for r in rs)}/{n} | {sum(r['outcome']=='blocked' for r in rs)}/{n} | {sum(r['outcome']=='SILENT_WRONG' for r in rs)}/{n} | {sum(bool(r['e2e_after_resolving_identical']) for r in rs)}/{n} |")
    out = "\n".join(L + agg) + "\n\n*oracle-supplied enum labels (what an agent/human would provide through `set_enum_mapping`)\n"
    (ROOT / "benchmarks/results/ingest.md").write_text(out); print(out)
if __name__ == "__main__": main()
