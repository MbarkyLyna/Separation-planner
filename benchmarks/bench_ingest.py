"""Benchmark the ingestion matcher on re-skinned copies of the demonstration portfolio: languages in the built-in lexicon
(EN/DE/FR/ES) and languages outside it (IT/NL, PT/SV), in standard and adjacency-list layouts. Reports table detection,
column-mapping P/R/F1, unresolved enum labels, whether the plan produced is identical to the canonical plan (zero-shot,
strict mode) and after confirmation and enum resolution (reference labels)."""
import json, pathlib, sys, tempfile
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src"), str(ROOT / "benchmarks")]
from variants import make_variant, BUILTIN, LANG_B, LANG_C
from separation_planner.ingest import load_portfolio
from separation_planner.pipeline import analyse, PortfolioNotReady

canon = load_portfolio(ROOT / "data/portfolio"); cres = analyse(canon)
C_WAVE, C_SCC = cres["seq"]["wave_of"], {tuple(c) for c in cres["seq"]["sccs"]}

def e2e(p, ack=()):
    """ack='all' models a human who read the mapping report and CONFIRMED the heuristic mappings; the default (strict) is what ships."""
    try:
        r = analyse(p, acknowledge=ack)
    except PortfolioNotReady: return "blocked", False
    except Exception: return 0.0, False
    w = r["seq"]["wave_of"]; same = sum(w.get(n) == v for n, v in C_WAVE.items()) / len(C_WAVE)
    return same, (w == C_WAVE and {tuple(c) for c in r["seq"]["sccs"]} == C_SCC)

def run_one(d, truth):
    try: p = load_portfolio(d)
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
        try: node2, ident2 = e2e(load_portfolio(d, ov), ack="all")
        except Exception: node2, ident2 = 0.0, False
    return {"table_acc": round(tacc, 3), "col_P": round(P, 3), "col_R": round(R, 3), "col_f1": round(F, 3), "unresolved": unres,
            "outcome": outcome, "e2e_node_acc": node_acc if isinstance(node_acc, str) else round(node_acc, 3), "e2e_identical": ident, "e2e_after_resolving_identical": ident2,
            "weak_mappings": sum(1 for c in rep["columns"] if c["score"] < 0.5)}

def main():
    sets = [(l, "standard", "built-in lexicon (EN/DE/FR/ES)") for l in BUILTIN] + [(l, lay, "outside lexicon (IT/NL)") for l in LANG_B for lay in ("standard", "adjacency")] \
         + [(l, lay, "outside lexicon (PT/SV)") for l in LANG_C for lay in ("standard", "adjacency")]
    res = {}
    with tempfile.TemporaryDirectory() as tmp:
        for lang, layout, grp in sets:
            d = pathlib.Path(tmp) / f"{lang}_{layout}"; truth = make_variant(ROOT / "data/portfolio", d, lang, layout)
            res[f"{lang}/{layout}"] = {"group": grp, **run_one(d, truth)}
    (ROOT / "benchmarks/results/ingest.json").write_text(json.dumps(res, indent=1))
    L = ["| dataset | group | tables | col F1 | unresolved labels | outcome (strict, zero-shot) | identical after confirmation + label resolution* |", "|---|---|---|---|---|---|---|"]
    for k, r in res.items(): L.append(f"| {k} | {r['group']} | {r['table_acc']} | {r['col_f1']} | {r['unresolved']} | {r['outcome']} | {'yes' if r['e2e_after_resolving_identical'] else 'NO'} |")
    groups = list(dict.fromkeys(v["group"] for v in res.values()))
    agg = ["", "| group | n | col F1 (mean) | tables acc | identical zero-shot | blocked (fail-closed) | silently wrong | identical after confirmation + resolution* |", "|---|---|---|---|---|---|---|---|"]
    for g in groups:
        rs = [v for v in res.values() if v["group"] == g]; n = len(rs)
        agg.append(f"| {g} | {n} | {sum(r['col_f1'] for r in rs)/n:.3f} | {sum(r['table_acc'] for r in rs)/n:.3f} | {sum(r['outcome']=='identical' for r in rs)}/{n} | {sum(r['outcome']=='blocked' for r in rs)}/{n} | {sum(r['outcome']=='SILENT_WRONG' for r in rs)}/{n} | {sum(bool(r['e2e_after_resolving_identical']) for r in rs)}/{n} |")
    out = "\n".join(L + agg) + "\n\n*reference enum labels, i.e. what a person or the LLM resolver supplies and a person confirms\n"
    (ROOT / "benchmarks/results/ingest.md").write_text(out); print(out)

if __name__ == "__main__": main()
