from __future__ import annotations
import datetime as dt
from .ingest import load_portfolio
from .validate import validate
from .engine import build_graph, scoped, sequence, check_constraints
from .planning import boundary_dependencies, tsa_schedule, risk_register, asset_risk_ranking

class PortfolioNotReady(Exception):
    """Raised instead of producing a plan from an invalid portfolio (fail closed)."""
    def __init__(self, issues, unresolved):
        self.issues, self.unresolved = issues, unresolved
        super().__init__(f"{len(issues)} blocking validation errors; unresolved enum labels: {unresolved}")

def analyse(portfolio, strict=True, max_per_wave=None, start=dt.date(2027, 1, 11), wave_weeks=6, hypercare_weeks=4, ingest_report=None):
    val = validate(portfolio)
    if strict and not val["ok"]:
        raise PortfolioNotReady([i for i in val["issues"] if i["severity"] == "error"], portfolio.report.get("unresolved", {}))
    G = build_graph(portfolio); S = scoped(G); seq = sequence(S, max_per_wave)
    violations = check_constraints(S, seq["wave_of"], seq["comp_of"], max_per_wave)
    bd = boundary_dependencies(G, portfolio)
    tsa = tsa_schedule(portfolio, seq["wave_of"], len(seq["waves"]), start, wave_weeks, hypercare_weeks)
    R = risk_register(G, S, portfolio, seq, tsa, bd)
    return {"G": G, "S": S, "seq": seq, "violations": violations, "boundary": bd, "tsa": tsa, "risks": R, "asset_ranking": asset_risk_ranking(R),
            "validation": val, "ingest_report": ingest_report or portfolio.report, "generated": dt.date.today().isoformat(),
            "params": {"max_per_wave": max_per_wave, "start": str(start), "wave_weeks": wave_weeks, "hypercare_weeks": hypercare_weeks}}

def run(path, out_dir=None, **kw):
    p = load_portfolio(path, overrides=kw.pop("overrides", None)); res = analyse(p, **kw)
    if out_dir:
        from .reports import write_all; res["files"] = write_all(res, out_dir)
    return p, res
