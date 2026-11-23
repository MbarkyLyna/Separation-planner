import argparse, json, datetime as dt
from .pipeline import run
def main(argv=None):
    ap = argparse.ArgumentParser(prog="separation-planner"); sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run", help="import → validate → sequence → deliverables")
    r.add_argument("--data", default="data/portfolio"); r.add_argument("--out", default="outputs/demo"); r.add_argument("--max-per-wave", type=int)
    r.add_argument("--start", default="2027-01-11"); r.add_argument("--wave-weeks", type=int, default=6); r.add_argument("--reference")
    c = sp.add_parser("cypher"); c.add_argument("--data", default="data/portfolio"); c.add_argument("--out", default="neo4j/graph.cypher")
    a = ap.parse_args(argv)
    if a.cmd == "run":
        p, res = run(a.data, a.out, max_per_wave=a.max_per_wave, start=dt.date.fromisoformat(a.start), wave_weeks=a.wave_weeks)
        print(f"waves={len(res['seq']['waves'])} sccs={res['seq']['sccs']} violations={len(res['violations'])} risks={len(res['risks'])} validation_ok={res['validation']['ok']}")
        if a.reference:
            from .evaluate import evaluate, to_markdown; m = evaluate(res, a.reference)
            open(f"{a.out}/evaluation.md", "w").write(to_markdown(m)); json.dump(m, open(f"{a.out}/evaluation.json", "w"), indent=2); print(to_markdown(m))
    else:
        from .pipeline import analyse; from .neo4j_io import cypher_export, write_wave_property_cypher; from .ingest import load_portfolio
        p = load_portfolio(a.data); res = analyse(p); open(a.out, "w").write(cypher_export(p, res["G"]) + write_wave_property_cypher(res["seq"]["wave_of"])); print("wrote", a.out)
if __name__ == "__main__": main()
