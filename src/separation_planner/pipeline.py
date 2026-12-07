from __future__ import annotations
import datetime as dt
from .ingest import load_portfolio, blocking_warnings
from .validate import validate
from .engine import build_graph, scoped, sequence, check_constraints
from .planning import boundary_dependencies, tsa_schedule, risk_register, asset_risk_ranking, default_start

class PortfolioNotReady(Exception):
    """Raised instead of producing a plan from an invalid or unconfirmed portfolio (fail closed)."""
    def __init__(self, issues, unresolved, warnings=None):
        self.issues, self.unresolved, self.warnings = issues, unresolved, warnings or {}
        head = "; ".join(f"{i['code']}: {i['message']}" for i in issues[:5]) + (" ..." if len(issues) > 5 else "")
        wtxt = "; ".join(f"{c} x{len(v)} (e.g. {v[0]})" for c, v in self.warnings.items())
        super().__init__(" | ".join(x for x in (f"{len(issues)} blocking validation error(s): {head}" if issues else "",
                         f"unresolved enum labels: {unresolved}" if unresolved else "",
                         f"unconfirmed ingestion warnings (confirm, then re-run with acknowledge=[codes]): {wtxt}" if wtxt else "") if x))

def analyse(portfolio, strict=True, max_per_wave=None, start=None, wave_weeks=6, hypercare_weeks=4, ingest_report=None, as_of=None, acknowledge=()):
    if max_per_wave is not None and max_per_wave < 1: raise ValueError("max_per_wave must be >= 1")
    if wave_weeks < 1 or hypercare_weeks < 0: raise ValueError("wave_weeks must be >= 1 and hypercare_weeks >= 0")
    as_of = as_of or dt.date.today(); start_defaulted = start is None; start = start or default_start(as_of)
    val = validate(portfolio)
    ack = {"*"} if acknowledge == "all" else set(acknowledge or ())
    pending = {c: w for c, w in blocking_warnings(portfolio.report).items() if "*" not in ack and c not in ack}
    if strict and (not val["ok"] or pending):
        raise PortfolioNotReady([i for i in val["issues"] if i["severity"] == "error"], portfolio.report.get("unresolved", {}), pending)
    G = build_graph(portfolio); S = scoped(G); seq = sequence(S, max_per_wave)
    violations = check_constraints(S, seq["wave_of"], seq["comp_of"], max_per_wave)
    bd = boundary_dependencies(G, portfolio)
    tsa = tsa_schedule(portfolio, seq["wave_of"], len(seq["waves"]), start, wave_weeks, hypercare_weeks)
    R = risk_register(G, S, portfolio, seq, tsa, bd, as_of)
    prov = portfolio.report.get("provenance") or {"source": "unspecified"}
    return {"G": G, "S": S, "seq": seq, "violations": violations, "boundary": bd, "tsa": tsa, "risks": R, "asset_ranking": asset_risk_ranking(R),
            "validation": val, "ingest_report": ingest_report or portfolio.report, "generated": as_of.isoformat(), "provenance": prov,
            "acknowledged_warnings": sorted(ack), "unconfirmed_warnings": sorted(pending),
            "params": {"max_per_wave": max_per_wave, "start": str(start), "start_defaulted": start_defaulted, "wave_weeks": wave_weeks, "hypercare_weeks": hypercare_weeks, "as_of": str(as_of)}}

def run(path, out_dir=None, llm_resolve=False, llm_client=None, **kw):
    """llm_resolve=True lets the model propose classes for enum labels the lexicon cannot map (see llm_resolver); a person must still confirm them."""
    ov = kw.pop("overrides", None)
    if llm_resolve:
        from .llm_resolver import resolve_with_llm; p, _ = resolve_with_llm(path, llm_client, ov)
    else: p = load_portfolio(path, overrides=ov)
    res = analyse(p, **kw)
    if out_dir:
        from .reports import write_all; res["files"] = write_all(res, out_dir)
    return p, res
