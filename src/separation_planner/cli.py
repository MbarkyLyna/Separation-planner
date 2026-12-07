import argparse, json, sys, datetime as dt
from .pipeline import run, analyse, PortfolioNotReady
from .ingest import load_portfolio, IngestError
from .llm_resolver import LLMError

def _ack(v): return "all" if v == ["all"] else v

def main(argv=None):
    ap = argparse.ArgumentParser(prog="separation-planner"); sp = ap.add_subparsers(dest="cmd", required=True)
    r = sp.add_parser("run", help="import -> validate -> sequence -> deliverables")
    r.add_argument("--data", default="data/portfolio"); r.add_argument("--out", default="outputs/demo"); r.add_argument("--max-per-wave", type=int)
    r.add_argument("--start", help="Day-1 date YYYY-MM-DD (default: first Monday >= 8 weeks from today, flagged in the manifest)"); r.add_argument("--wave-weeks", type=int, default=6)
    r.add_argument("--hypercare-weeks", type=int, default=4); r.add_argument("--reference", help="reference plan YAML to evaluate against"); r.add_argument("--title")
    r.add_argument("--llm-resolve", action="store_true", help="let the model propose classes for unmapped enum labels (needs ANTHROPIC_API_KEY); you must still --acknowledge LLM_RESOLVED_ENUM")
    r.add_argument("--as-of", help="analysis date YYYY-MM-DD (default today; pin it for reproducible output)")
    r.add_argument("--acknowledge", nargs="*", default=[], metavar="CODE", help="ingestion warning codes you have CONFIRMED (or 'all')")
    e = sp.add_parser("evaluate", help="evaluate a plan against a reference YAML"); e.add_argument("--data", default="data/portfolio"); e.add_argument("--reference", required=True)
    e.add_argument("--start"); e.add_argument("--acknowledge", nargs="*", default=[])
    c = sp.add_parser("cypher", help="write idempotent Cypher"); c.add_argument("--data", default="data/portfolio"); c.add_argument("--out", default="neo4j/graph.cypher"); c.add_argument("--acknowledge", nargs="*", default=[])
    n = sp.add_parser("push", help="push the graph to a live Neo4j (needs `pip install neo4j`)"); n.add_argument("--data", default="data/portfolio")
    n.add_argument("--uri", required=True); n.add_argument("--user", required=True); n.add_argument("--password-env", default="NEO4J_PASSWORD", help="name of the env var holding the password")
    n.add_argument("--database"); n.add_argument("--replace", action="store_true", help="delete existing Asset/Contract/TSAService nodes first"); n.add_argument("--acknowledge", nargs="*", default=[])
    a = ap.parse_args(argv)
    date = lambda x: dt.date.fromisoformat(x) if x else None
    try:
        if a.cmd == "run":
            p, res = run(a.data, a.out, max_per_wave=a.max_per_wave, start=date(a.start), wave_weeks=a.wave_weeks, hypercare_weeks=a.hypercare_weeks, as_of=date(a.as_of), acknowledge=_ack(a.acknowledge), llm_resolve=a.llm_resolve)
            print(f"waves={len(res['seq']['waves'])} sccs={res['seq']['sccs']} violations={len(res['violations'])} risks={len(res['risks'])} validation_ok={res['validation']['ok']} provenance={res['provenance'].get('source')}")
            if res["violations"]: print("CONSTRAINT VIOLATIONS:", res["violations"], file=sys.stderr); return 2
            if a.reference:
                from .evaluate import evaluate, to_markdown; m = evaluate(res, a.reference)
                with open(f"{a.out}/evaluation.md", "w", encoding="utf-8") as f: f.write(to_markdown(m))
                with open(f"{a.out}/evaluation.json", "w", encoding="utf-8") as f: json.dump(m, f, indent=2)
                print(to_markdown(m))
        elif a.cmd == "evaluate":
            from .evaluate import evaluate, to_markdown
            res = analyse(load_portfolio(a.data), start=date(a.start), acknowledge=_ack(a.acknowledge)); print(to_markdown(evaluate(res, a.reference)))
        elif a.cmd == "cypher":
            from .neo4j_io import cypher_export, write_wave_property_cypher
            p = load_portfolio(a.data); res = analyse(p, acknowledge=_ack(a.acknowledge))
            with open(a.out, "w", encoding="utf-8") as f: f.write(cypher_export(p, res["G"]) + write_wave_property_cypher(res["seq"]["wave_of"]))
            print("wrote", a.out)
        elif a.cmd == "push":
            import os; from .neo4j_io import graph_payload, push
            pw = os.environ.get(a.password_env)
            if not pw: print(f"error: set the {a.password_env} environment variable", file=sys.stderr); return 2
            p = load_portfolio(a.data); res = analyse(p, acknowledge=_ack(a.acknowledge))
            print(push(a.uri, a.user, pw, graph_payload(p, res["G"], res["seq"]["wave_of"]), database=a.database, replace=a.replace))
    except PortfolioNotReady as ex: print(f"NOT READY: {ex}", file=sys.stderr); return 1
    except (IngestError, LLMError, FileNotFoundError, ValueError) as ex: print(f"error: {type(ex).__name__}: {ex}", file=sys.stderr); return 2
    return 0

if __name__ == "__main__": sys.exit(main())
