"""Minimal Model Context Protocol server (JSON-RPC 2.0 over stdio, newline-delimited), stdlib only.
Implements initialize / tools/list / tools/call / ping. Run:  python -m separation_planner.mcp_server"""
from __future__ import annotations
import json, logging, os, sys, threading, datetime as dt, pathlib
from . import __version__
from .ingest import load_portfolio, blocking_warnings, BLOCKING_WARNINGS
from .validate import validate
from .engine import dependency_map, sccs as _sccs
from .pipeline import analyse
from .neo4j_io import cypher_export, write_wave_property_cypher

SUPPORTED_PROTOCOLS = ("2025-06-18", "2025-03-26", "2024-11-05")
log = logging.getLogger("separation_planner.mcp")

def allowed_roots():
    """Directories the server may read from / write to. SEPARATION_PLANNER_ROOTS (os.pathsep-separated); default: the working directory."""
    raw = os.environ.get("SEPARATION_PLANNER_ROOTS")
    return [pathlib.Path(x).resolve() for x in raw.split(os.pathsep) if x] if raw else [pathlib.Path.cwd().resolve()]

def safe_path(p, what="path", must_exist=False):
    if not isinstance(p, str) or not p: raise ValueError(f"{what} must be a non-empty string")
    q = pathlib.Path(p).expanduser().resolve()
    if not any(q == r or r in q.parents for r in allowed_roots()):
        raise PermissionError(f"{what} {p!r} is outside the allowed roots {[str(r) for r in allowed_roots()]} (set SEPARATION_PLANNER_ROOTS)")
    if must_exist and not q.exists(): raise FileNotFoundError(f"{what} {p!r} does not exist")
    return q

class Session:
    def __init__(self): self.p = None; self.res = None; self.overrides = {}; self.path = None; self.params = {}; self.ack = set()
S = Session(); LOCK = threading.RLock()

def _need():
    if S.p is None: raise ValueError("No portfolio loaded. Call import_portfolio first.")
def _analyse():
    _need()
    if S.res is None: S.res = analyse(S.p, acknowledge=S.ack, **S.params)
    return S.res
def _date(s): return dt.date.fromisoformat(s)

def _load(path, overrides):
    return load_portfolio(path, overrides)                # may raise: callers assign session state only on success

def t_import(a):
    path = safe_path(a["path"], "path", must_exist=True); ov = a.get("enum_overrides") or {}
    p = _load(path, ov)                              # transactional: a failed import leaves the previous session intact
    S.path, S.overrides, S.p, S.res, S.ack = path, ov, p, None, set()
    return {"tables": {t: len(r) for t, r in S.p.tables.items()}, "provenance": S.p.report.get("provenance"), "mapping_report": S.p.report,
            "blocking_warnings": {c: len(v) for c, v in blocking_warnings(S.p.report).items()},
            "next": "Resolve UNRESOLVED_ENUM via set_enum_mapping; confirm the other blocking warnings with the user, then acknowledge_warnings; then validate_portfolio."
                    if S.p.report["unresolved"] or blocking_warnings(S.p.report) else "validate_portfolio"}
def t_enum(a):
    _need(); ov = {c: dict(m) for c, m in S.overrides.items()}; ov.setdefault(a["column"], {})[a["label"]] = a["value"]
    p = _load(S.path, ov); S.overrides, S.p, S.res = ov, p, None
    return {"unresolved": S.p.report["unresolved"], "overrides": S.overrides}
def t_llm(a):
    _need(); from .llm_resolver import resolve_with_llm
    p, audit = resolve_with_llm(S.path, overrides=S.overrides)               # transactional: a model failure leaves the session untouched
    S.p, S.res = p, None
    return {**audit, "still_unresolved": p.report["unresolved"], "next": "Show every accepted mapping to the user. Only after the USER confirms, call acknowledge_warnings with LLM_RESOLVED_ENUM. Resolve 'needs_human' labels with the user via set_enum_mapping."}
def t_ack(a):
    _need(); codes = a["codes"]; known = set(BLOCKING_WARNINGS) | {"*"}
    bad = [c for c in codes if c not in known]
    if bad: raise ValueError(f"unknown warning code(s) {bad}; known: {sorted(BLOCKING_WARNINGS)}")
    S.ack |= set(codes); S.res = None
    return {"acknowledged": sorted(S.ack), "still_blocking": {c: v for c, v in blocking_warnings(S.p.report).items() if c not in S.ack and "*" not in S.ack}}
def t_validate(a): _need(); return validate(S.p)
def t_list(a):
    r = _analyse(); G = r["G"]; k = a.get("kind"); sc = a.get("scope"); lim = int(a.get("limit", 1000)); off = int(a.get("offset", 0))
    rows = [{"id": n, **{x: d.get(x) for x in ("kind", "name", "scope", "criticality")}} for n, d in sorted(G.nodes(data=True))
            if (not k or d["kind"] == k) and (not sc or d["scope"] == sc)]
    return {"total": len(rows), "offset": off, "items": rows[off: off + lim]}
def t_map(a): return dependency_map(_analyse()["G"], a["asset"], a.get("direction", "both"), a.get("depth"))
def t_cycles(a): r = _analyse(); return {"sccs": r["seq"]["sccs"], "note": "Each cluster must be cut over jointly or decoupled first."}
def t_waves(a):
    new = dict(S.params)
    if "max_assets_per_wave" in a: new["max_per_wave"] = a["max_assets_per_wave"]
    if a.get("start"): new["start"] = _date(a["start"])
    if a.get("wave_weeks"): new["wave_weeks"] = a["wave_weeks"]
    if a.get("hypercare_weeks") is not None: new["hypercare_weeks"] = a["hypercare_weeks"]
    if new != S.params: S.params, S.res = new, None
    r = _analyse(); return {"params": r["params"], "waves": [{"wave": w["wave"], "cutover": str(r["tsa"]["wave_dates"][w["wave"]]), "members": w["members"], "clusters": w["clusters"]} for w in r["seq"]["waves"]]}
def t_check(a): r = _analyse(); return {"ok": not r["violations"], "violations": r["violations"], "edges_checked": r["S"].number_of_edges()}
def t_boundary(a): return _analyse()["boundary"]
def t_tsa(a):
    r = _analyse()["tsa"]; return {"start": str(r["start"]), "rows": [{**x, "exit_date": str(x["exit_date"]) if x["exit_date"] else None, "term_end": str(x["term_end"]) if x["term_end"] else None} for x in r["rows"]]}
def t_risks(a): r = _analyse(); return {"top": r["risks"][: int(a.get("limit", 15))], "asset_ranking": [{"asset": x, **v} for x, v in r["asset_ranking"][:10]]}
def t_generate(a):
    from .reports import write_all; out = safe_path(a.get("out_dir", "outputs"), "out_dir"); return write_all(_analyse(), out, a.get("title"))
def t_eval(a):
    from .evaluate import evaluate; ref = safe_path(a["reference_path"], "reference_path", must_exist=True); return evaluate(_analyse(), ref)
def t_cypher(a):
    dest = safe_path(a["path"], "path") if a.get("path") else None
    r = _analyse(); c = cypher_export(S.p, r["G"]) + write_wave_property_cypher(r["seq"]["wave_of"]); n = sum(1 for l in c.splitlines() if l.endswith(";"))
    if dest: dest.write_text(c, encoding="utf-8"); return {"written": str(dest), "statements": n}
    return {"statements": n, "cypher_head": c[:1500]}

STR = {"type": "string"}
def sch(props=None, req=()): return {"type": "object", "properties": props or {}, "required": list(req)}
TOOLS = {
 "import_portfolio": (t_import, "Import a portfolio folder of CSVs (any supported language/layout). Returns the column-mapping report and unresolved enum labels.", sch({"path": STR, "enum_overrides": {"type": "object"}}, ["path"])),
 "set_enum_mapping": (t_enum, "Resolve an unmapped enum label (e.g. column=scope, label='overdragen', value='carve'|'retain'|'shared') and re-import.", sch({"column": STR, "label": STR, "value": STR}, ["column", "label", "value"])),
 "validate_portfolio": (t_validate, "Referential-integrity and completeness validation of the imported portfolio.", sch()),
 "list_assets": (t_list, "List assets (paged), optionally filtered by kind (application|datastore|infrastructure) and scope (carve|retain|shared).", sch({"kind": STR, "scope": STR, "limit": {"type": "integer"}, "offset": {"type": "integer"}})),
 "get_dependency_map": (t_map, "Upstream (depends on) and downstream (depended on by) transitive dependency map for one asset.", sch({"asset": STR, "direction": {"type": "string", "enum": ["both", "upstream", "downstream"]}, "depth": {"type": "integer"}}, ["asset"])),
 "find_cycles": (t_cycles, "Strongly connected components (circular dependencies) among in-scope assets.", sch()),
 "compute_waves": (t_waves, "Compute separation waves (topological layers of the SCC-condensed graph). Optional capacity cap, Day-1 start date (ISO), wave length and hypercare in weeks. Unset parameters keep their previous value; if no start is given a start date is derived from today and flagged in params.start_defaulted.", sch({"max_assets_per_wave": {"type": ["integer", "null"]}, "start": STR, "wave_weeks": {"type": "integer"}, "hypercare_weeks": {"type": "integer"}})),
 "resolve_enum_labels_with_llm": (t_llm, "Ask the configured Claude model to classify enum labels that the lexicon could not map. Only the column header and the labels are sent. High-confidence answers are applied and raise the blocking warning LLM_RESOLVED_ENUM; the rest stay unresolved. Requires ANTHROPIC_API_KEY on the server.", sch()),
 "acknowledge_warnings": (t_ack, "After the USER has confirmed them, acknowledge blocking ingestion warnings by code (e.g. INTERFACE_DIRECTION_BY_COLUMN_ORDER, LOW_CONFIDENCE_MAPPING). Planning stays blocked until every blocking warning is resolved or acknowledged.", sch({"codes": {"type": "array", "items": STR}}, ["codes"])),
 "check_constraints": (t_check, "Independently verify that every dependency is in an earlier wave (or the same SCC).", sch()),
 "boundary_dependencies": (t_boundary, "Dependencies crossing the ParentCo/NewCo boundary, with TSA coverage.", sch()),
 "tsa_exit_schedule": (t_tsa, "TSA exit dates vs. term ends, gaps and overhangs.", sch()),
 "risk_register": (t_risks, "Rule-based risk register (top N) and per-asset aggregated ranking.", sch({"limit": {"type": "integer"}})),
 "generate_deliverables": (t_generate, "Write separation_plan.md, cutover_runbook_draft.md, tsa_exit_schedule.md/.csv, risk_register.md/.csv, waves.csv to out_dir.", sch({"out_dir": STR, "title": STR})),
 "evaluate_against_reference": (t_eval, "Compare the computed plan against a reference YAML.", sch({"reference_path": STR}, ["reference_path"])),
 "export_cypher": (t_cypher, "Export the graph (incl. wave assignment) as idempotent Cypher for Neo4j.", sch({"path": STR})),
}

def _err(i, code, msg, data=None):
    e = {"code": code, "message": msg}
    if data is not None: e["data"] = data
    return {"jsonrpc": "2.0", "id": i, "error": e}

def handle(msg):
    if isinstance(msg, list):                                       # JSON-RPC batch (tolerated)
        out = [x for x in (handle(m) for m in msg) if x is not None]; return out or None
    if not isinstance(msg, dict) or msg.get("jsonrpc") != "2.0" or not isinstance(msg.get("method"), str):
        return _err(msg.get("id") if isinstance(msg, dict) else None, -32600, "invalid request")
    m, i = msg["method"], msg.get("id")
    if i is None: return None                                       # notification (e.g. notifications/initialized): no reply
    params = msg.get("params") or {}
    if not isinstance(params, dict): return _err(i, -32602, "params must be an object")
    try:
        if m == "initialize":
            want = params.get("protocolVersion")
            return {"jsonrpc": "2.0", "id": i, "result": {"protocolVersion": want if want in SUPPORTED_PROTOCOLS else SUPPORTED_PROTOCOLS[0],
                    "capabilities": {"tools": {"listChanged": False}}, "serverInfo": {"name": "separation-planner", "version": __version__}}}
        if m == "ping": return {"jsonrpc": "2.0", "id": i, "result": {}}
        if m == "tools/list":
            return {"jsonrpc": "2.0", "id": i, "result": {"tools": [{"name": n, "description": d, "inputSchema": sc} for n, (_, d, sc) in TOOLS.items()]}}
        if m == "tools/call":
            name = params.get("name")
            if name not in TOOLS: return _err(i, -32602, f"unknown tool {name!r}")
            args = params.get("arguments") or {}
            if not isinstance(args, dict): return _err(i, -32602, "arguments must be an object")
            missing = [r for r in TOOLS[name][2]["required"] if r not in args]
            try:
                if missing: raise ValueError(f"missing required argument(s): {missing}")
                with LOCK: out = TOOLS[name][0](args)
                return {"jsonrpc": "2.0", "id": i, "result": {"content": [{"type": "text", "text": json.dumps(out, default=str, ensure_ascii=False)}], "isError": False}}
            except Exception as e:                                   # tool-level failure: reported to the model, server keeps running
                log.warning("tool %s failed: %s: %s", name, type(e).__name__, e)
                return {"jsonrpc": "2.0", "id": i, "result": {"content": [{"type": "text", "text": f"{type(e).__name__}: {e}"}], "isError": True}}
        return _err(i, -32601, f"method not found: {m}")
    except Exception as e:
        log.exception("internal error"); return _err(i, -32603, f"internal error: {type(e).__name__}")

def main():
    logging.basicConfig(stream=sys.stderr, level=os.environ.get("SEPARATION_PLANNER_LOG", "WARNING"))        # stdout is reserved for the protocol
    for line in sys.stdin:
        line = line.strip()
        if not line: continue
        try: out = handle(json.loads(line))
        except json.JSONDecodeError: out = _err(None, -32700, "parse error")
        except Exception: log.exception("unhandled"); out = _err(None, -32603, "internal error")
        if out is not None:
            try: sys.stdout.write(json.dumps(out, default=str, ensure_ascii=False) + "\n"); sys.stdout.flush()
            except BrokenPipeError: break
if __name__ == "__main__": main()
