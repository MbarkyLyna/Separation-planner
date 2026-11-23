"""Minimal Model Context Protocol server (JSON-RPC 2.0 over stdio, newline-delimited), stdlib only.
Implements initialize / tools/list / tools/call / ping. Run:  python -m separation_planner.mcp_server"""
from __future__ import annotations
import json, sys, datetime as dt, pathlib, traceback
from . import __version__
from .ingest import load_portfolio
from .engine import dependency_map, sccs as _sccs
from .pipeline import analyse
from .neo4j_io import cypher_export, write_wave_property_cypher

class Session:
    def __init__(self): self.p = None; self.res = None; self.overrides = {}; self.path = None; self.params = {}
S = Session()

def _need():
    if S.p is None: raise ValueError("No portfolio loaded. Call import_portfolio first.")
def _analyse():
    _need()
    if S.res is None: S.res = analyse(S.p, **S.params)
    return S.res
def _date(s): return dt.date.fromisoformat(s)

def t_import(a):
    S.path, S.overrides = a["path"], a.get("enum_overrides") or S.overrides; S.res = None
    S.p = load_portfolio(S.path, a.get("matcher", "M4_structural"), S.overrides)
    return {"tables": {t: len(r) for t, r in S.p.tables.items()}, "mapping_report": S.p.report,
            "next": "Resolve any UNRESOLVED_ENUM via set_enum_mapping, then validate_portfolio." if S.p.report["unresolved"] else "validate_portfolio"}
def t_enum(a):
    _need(); S.overrides.setdefault(a["column"], {})[a["label"]] = a["value"]; S.res = None
    S.p = load_portfolio(S.path, a.get("matcher", "M4_structural"), S.overrides)
    return {"unresolved": S.p.report["unresolved"], "overrides": S.overrides}
def t_validate(a): _need(); from .validate import validate; return validate(S.p)
def t_list(a):
    r = _analyse(); G = r["G"]; k = a.get("kind"); sc = a.get("scope")
    return [{"id": n, **{x: d.get(x) for x in ("kind", "name", "scope", "criticality")}} for n, d in sorted(G.nodes(data=True))
            if (not k or d["kind"] == k) and (not sc or d["scope"] == sc)]
def t_map(a): return dependency_map(_analyse()["G"], a["asset"], a.get("direction", "both"), a.get("depth"))
def t_cycles(a): r = _analyse(); return {"sccs": r["seq"]["sccs"], "note": "Each cluster must be cut over jointly or decoupled first."}
def t_waves(a):
    mp = a.get("max_assets_per_wave")
    if mp != S.params.get("max_per_wave") or "start" in a or "wave_weeks" in a:
        S.params = {"max_per_wave": mp, **({"start": _date(a["start"])} if a.get("start") else {}), **({"wave_weeks": a["wave_weeks"]} if a.get("wave_weeks") else {})}; S.res = None
    r = _analyse(); return {"waves": [{"wave": w["wave"], "cutover": str(r["tsa"]["wave_dates"][w["wave"]]), "members": w["members"], "clusters": w["clusters"]} for w in r["seq"]["waves"]]}
def t_check(a): r = _analyse(); return {"ok": not r["violations"], "violations": r["violations"], "edges_checked": r["S"].number_of_edges()}
def t_boundary(a): return _analyse()["boundary"]
def t_tsa(a):
    r = _analyse()["tsa"]; return {"start": str(r["start"]), "rows": [{**x, "exit_date": str(x["exit_date"]), "term_end": str(x["term_end"])} for x in r["rows"]]}
def t_risks(a): r = _analyse(); return {"top": r["risks"][: a.get("limit", 15)], "asset_ranking": [{"asset": x, **v} for x, v in r["asset_ranking"][:10]]}
def t_generate(a):
    from .reports import write_all; r = _analyse(); return write_all(r, a.get("out_dir", "outputs"), a.get("title", "Separation Plan"))
def t_eval(a):
    from .evaluate import evaluate; return evaluate(_analyse(), a["reference_path"])
def t_cypher(a):
    r = _analyse(); c = cypher_export(S.p, r["G"]) + write_wave_property_cypher(r["seq"]["wave_of"])
    if a.get("path"): pathlib.Path(a["path"]).write_text(c, encoding="utf-8"); return {"written": a["path"], "statements": c.count(";\n")}
    return {"statements": c.count(";\n"), "cypher_head": c[:1500]}

STR = {"type": "string"}
def sch(props=None, req=()): return {"type": "object", "properties": props or {}, "required": list(req)}
TOOLS = {
 "import_portfolio": (t_import, "Import a portfolio folder of CSVs (any supported language/layout). Returns the column-mapping report and unresolved enum labels.", sch({"path": STR, "matcher": {"type": "string", "enum": ["M0_exact", "M1_lexicon", "M2_fuzzy", "M3_full", "M4_structural"]}, "enum_overrides": {"type": "object"}}, ["path"])),
 "set_enum_mapping": (t_enum, "Resolve an unmapped enum label (e.g. column=scope, label='overdragen', value='carve'|'retain'|'shared') and re-import.", sch({"column": STR, "label": STR, "value": STR}, ["column", "label", "value"])),
 "validate_portfolio": (t_validate, "Referential-integrity and completeness validation of the imported portfolio.", sch()),
 "list_assets": (t_list, "List assets, optionally filtered by kind (application|datastore|infrastructure) and scope (carve|retain|shared).", sch({"kind": STR, "scope": STR})),
 "get_dependency_map": (t_map, "Upstream (depends on) and downstream (depended on by) transitive dependency map for one asset.", sch({"asset": STR, "direction": {"type": "string", "enum": ["both", "upstream", "downstream"]}, "depth": {"type": "integer"}}, ["asset"])),
 "find_cycles": (t_cycles, "Strongly connected components (circular dependencies) among in-scope assets.", sch()),
 "compute_waves": (t_waves, "Compute separation waves (topological layers of the SCC-condensed graph). Optional capacity cap, start date, wave length in weeks.", sch({"max_assets_per_wave": {"type": "integer"}, "start": STR, "wave_weeks": {"type": "integer"}})),
 "check_constraints": (t_check, "Independently verify that every dependency is in an earlier wave (or the same SCC).", sch()),
 "boundary_dependencies": (t_boundary, "Dependencies crossing the ParentCo/NewCo boundary, with TSA coverage.", sch()),
 "tsa_exit_schedule": (t_tsa, "TSA exit dates vs. term ends, gaps and overhangs.", sch()),
 "risk_register": (t_risks, "Rule-based risk register (top N) and per-asset aggregated ranking.", sch({"limit": {"type": "integer"}})),
 "generate_deliverables": (t_generate, "Write separation_plan.md, cutover_runbook_draft.md, tsa_exit_schedule.md/.csv, risk_register.md/.csv, waves.csv to out_dir.", sch({"out_dir": STR, "title": STR})),
 "evaluate_against_reference": (t_eval, "Compare the computed plan against a hand-built reference YAML.", sch({"reference_path": STR}, ["reference_path"])),
 "export_cypher": (t_cypher, "Export the graph (incl. wave assignment) as idempotent Cypher for Neo4j.", sch({"path": STR})),
}

def handle(msg):
    m, i = msg.get("method"), msg.get("id")
    if i is None: return None                                   # notification
    try:
        if m == "initialize":
            return {"jsonrpc": "2.0", "id": i, "result": {"protocolVersion": (msg.get("params") or {}).get("protocolVersion", "2024-11-05"),
                    "capabilities": {"tools": {}}, "serverInfo": {"name": "separation-planner", "version": __version__}}}
        if m == "ping": return {"jsonrpc": "2.0", "id": i, "result": {}}
        if m == "tools/list":
            return {"jsonrpc": "2.0", "id": i, "result": {"tools": [{"name": n, "description": d, "inputSchema": s} for n, (_, d, s) in TOOLS.items()]}}
        if m == "tools/call":
            p = msg["params"]; name = p["name"]
            if name not in TOOLS: return {"jsonrpc": "2.0", "id": i, "error": {"code": -32602, "message": f"unknown tool {name}"}}
            try:
                out = TOOLS[name][0](p.get("arguments") or {})
                return {"jsonrpc": "2.0", "id": i, "result": {"content": [{"type": "text", "text": json.dumps(out, default=str, ensure_ascii=False)}], "isError": False}}
            except Exception as e:
                return {"jsonrpc": "2.0", "id": i, "result": {"content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}], "isError": True}}
        return {"jsonrpc": "2.0", "id": i, "error": {"code": -32601, "message": f"method not found: {m}"}}
    except Exception as e:
        return {"jsonrpc": "2.0", "id": i, "error": {"code": -32603, "message": str(e), "data": traceback.format_exc()}}

def main():
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        try: out = handle(json.loads(line))
        except json.JSONDecodeError: out = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "parse error"}}
        if out is not None: sys.stdout.write(json.dumps(out, default=str) + "\n"); sys.stdout.flush()
if __name__ == "__main__": main()
