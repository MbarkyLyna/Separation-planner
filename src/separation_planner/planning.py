"""Boundary dependencies, TSA exit schedule, risk register: the analytic layer on top of the sequencing result."""
from __future__ import annotations
import calendar
import datetime as dt
from .engine import INSCOPE

def add_months(d, m):
    y, mo = divmod(d.month - 1 + m, 12)
    return dt.date(d.year + y, mo + 1, min(d.day, calendar.monthrange(d.year + y, mo + 1)[1]))

def default_start(as_of, lead_weeks=8):
    """First Monday at least `lead_weeks` after `as_of`. Used only when the caller gives no Day-1 date, and recorded in the plan params."""
    d = as_of + dt.timedelta(weeks=lead_weeks)
    return d + dt.timedelta(days=(7 - d.weekday()) % 7)

def boundary_dependencies(G, p):
    """Edges crossing the ParentCo/NewCo boundary. forward: in-scope asset depends on a retained asset (needs TSA).
    reverse: retained asset depends on an in-scope asset (needs reverse TSA / continued access)."""
    supports = {}
    for t in p.tables["tsa_services"]:
        for x in t.get("supports") or []: supports.setdefault(x, []).append(t["tsa_id"])
    out = []
    for u, v, d in G.edges(data=True):
        su, sv = G.nodes[u].get("scope"), G.nodes[v].get("scope")
        if su in INSCOPE and sv == "retain":
            cov = sorted(set(supports.get(u, [])) | set(supports.get(v, [])))
            out.append({"direction": "forward", "from": u, "to": v, "via": sorted(d["types"]), "tsa_cover": cov, "covered": bool(cov)})
        elif su == "retain" and sv in INSCOPE:
            out.append({"direction": "reverse", "from": u, "to": v, "via": sorted(d["types"]), "tsa_cover": [], "covered": None})
    return sorted(out, key=lambda r: (r["direction"], r["from"], r["to"]))

def wave_dates(n_waves, start, wave_weeks):
    return {w: start + dt.timedelta(weeks=w * wave_weeks) for w in range(1, n_waves + 1)}   # cutover = end of wave

def tsa_schedule(p, wave_of, n_waves, start, wave_weeks=6, hypercare_weeks=4, overhang_months=3):
    dates = wave_dates(n_waves, start, wave_weeks); rows = []
    for t in p.tables["tsa_services"]:
        sup = [x for x in (t.get("supports") or []) if x in wave_of]
        term = t.get("term_months") or 0
        term_end = add_months(start, term) if term else None
        if not sup:
            rows.append({"tsa_id": t["tsa_id"], "name": t.get("name"), "supports": t.get("supports"), "last_wave": None, "exit_date": None,
                         "term_end": term_end, "status": "NO_IN_SCOPE_ASSETS", "months_delta": None, "cost_impact_keur": 0.0, "monthly_cost_keur": t.get("monthly_cost_keur") or 0}); continue
        lw = max(wave_of[x] for x in sup); exit_d = dates[lw] + dt.timedelta(weeks=hypercare_weeks)
        delta = None; status = "OK"; impact = 0.0; mc = t.get("monthly_cost_keur") or 0.0
        if term_end:
            delta = round((exit_d - term_end).days / 30.44, 1)       # >0 : exit later than TSA term
            if delta > 0: status = "GAP_EXTENSION_NEEDED"; impact = round(delta * mc, 1)
            elif -delta > overhang_months: status = "OVERHANG_SHORTEN_TERM"; impact = round(delta * mc, 1)  # negative = saving
        rows.append({"tsa_id": t["tsa_id"], "name": t.get("name"), "supports": sup, "last_wave": lw, "exit_date": exit_d,
                     "term_end": term_end, "status": status, "months_delta": delta, "cost_impact_keur": impact, "monthly_cost_keur": mc})
    rows.sort(key=lambda r: (r["exit_date"] is None, r["exit_date"] or dt.date.max, r["tsa_id"]))
    return {"start": start, "wave_weeks": wave_weeks, "hypercare_weeks": hypercare_weeks, "wave_dates": dates, "rows": rows}

def rating(score): return "Critical" if score >= 20 else "High" if score >= 12 else "Medium" if score >= 6 else "Low"

def risk_register(G, S, p, seq, tsa, boundary, as_of=None):
    R = []; T = p.tables; as_of = as_of or dt.date.today()
    crit = lambda n: G.nodes[n].get("criticality") or 3
    def add(cat, subj, desc, L, I, mit, owner="TBD"):
        R.append({"category": cat, "subjects": sorted(subj), "description": desc, "likelihood": L, "impact": I,
                  "score": L * I, "rating": rating(L * I), "mitigation": mit, "owner": owner})
    for c in seq["sccs"]:
        add("Circular dependency", c, f"{', '.join(c)} depend on each other and cannot be sequenced independently; joint cutover required.",
            4, max(crit(n) for n in c), "Cut over as one unit with a rehearsed rollback, or decouple via a temporary interface contract/anti-corruption layer first.")
    for k in T["contracts"]:
        cov = [x for x in k.get("covers") or [] if x in S]
        if not cov: continue
        L = {"no": 5, "consent": 3, "yes": 1}.get(k.get("assignable"), 3)
        if k.get("change_of_control") == "yes": L = min(5, L + 1)
        if L <= 1: continue
        add("Contract consent", cov, f"{k['contract_id']} {k.get('vendor')}: assignability={k.get('assignable')}, change-of-control={k.get('change_of_control')}; vendor consent or re-papering needed ({k.get('notice_months')} mo notice).",
            L, max(crit(x) for x in cov), "Open vendor negotiation immediately; secure consent/new NewCo contract before the wave's cutover; hold a TSA as fallback.")
    for k in T["contracts"]:                       # vendor notice must be servable BEFORE the earliest cutover that needs the contract
        cov = [x for x in k.get("covers") or [] if x in S]; nm_ = k.get("notice_months")
        if not cov or not nm_ or (k.get("assignable") == "yes" and k.get("change_of_control") != "yes"): continue
        first = min(tsa["wave_dates"][seq["wave_of"][x]] for x in cov); latest_notice = add_months(first, -nm_)
        if latest_notice < as_of:
            add("Contract notice window", cov, f"{k['contract_id']} {k.get('vendor')}: {nm_} months' notice is needed before the earliest cutover ({first}); the latest notice date {latest_notice} is already past (as of {as_of}).",
                4, max(crit(x) for x in cov), "Serve notice / start re-papering now, or defer the covered waves, or secure a TSA/extension that bridges the notice period.")
    for r in tsa["rows"]:
        if r["status"] == "GAP_EXTENSION_NEEDED":
            add("TSA gap", r["supports"], f"{r['tsa_id']} {r['name']}: planned exit {r['exit_date']} is {r['months_delta']} months after TSA term end {r['term_end']}.",
                4, max(crit(x) for x in r["supports"]), f"Negotiate extension option now (cost ≈ {r['cost_impact_keur']} kEUR) or pull supported waves forward.")
    for b in boundary:
        if b["direction"] == "forward" and not b["covered"]:
            add("Uncovered boundary dependency", [b["from"], b["to"]], f"{b['from']} depends on retained {b['to']} with no TSA covering it.", 5, crit(b["from"]),
                "Add a TSA service line (or build/clone the capability) before Day 1.")
    for n in S:
        if G.nodes[n].get("kind") != "application": continue
        fan = [u for u in S.predecessors(n)]
        if len(fan) >= 5:
            add("Single point of failure", [n], f"{n} {G.nodes[n].get('name')} is a direct dependency of {len(fan)} in-scope assets.", 3, max(crit(n), 4),
                "Separate early, stand up with redundancy, and freeze interface changes during dependent waves.")
    for d in T["datastores"]:
        sc = G.nodes[d["ds_id"]].get("scope")
        if sc == "shared" and d.get("classification") in ("personal", "confidential", "financial"):
            add("Shared regulated data", [d["ds_id"], d.get("owner")], f"{d['ds_id']} {d.get('name')} is shared across the boundary and classified {d.get('classification')}; data split needs legal basis and reconciliation.", 4, 4,
                "Define data-partitioning rules with Legal/DPO; run dry-run migrations with reconciliation counts.")
    for n, dd in S.nodes(data=True):
        if dd.get("kind") == "application" and dd.get("eol_year") and dd["eol_year"] <= 2028:
            add("End of life", [n], f"{n} {dd.get('name')} reaches end of life in {dd['eol_year']}; migrating a sunset system doubles effort.", 3, crit(n),
                "Decide migrate-vs-retire early; avoid investing in a NewCo clone of a retiring system.")
        if dd.get("kind") == "application" and dd.get("scope") == "shared" and crit(n) >= 4:
            add("Shared system split", [n], f"{n} {dd.get('name')} is shared (crit {crit(n)}); NewCo needs a clone/partition, not a move.", 3, crit(n),
                "Choose clone-and-trim vs. greenfield; fix cut-off date for data copy.")
    # same-asset dedupe is NOT done: each rule fires independently, aggregation is done per asset
    R.sort(key=lambda r: (-r["score"], r["category"], r["subjects"]))
    for i, r in enumerate(R, 1): r["id"] = f"RSK-{i:03d}"
    return R

def asset_risk_ranking(R):
    agg = {}
    for r in R:
        for s in r["subjects"]:
            a = agg.setdefault(s, {"max": 0, "sum": 0, "n": 0}); a["max"] = max(a["max"], r["score"]); a["sum"] += r["score"]; a["n"] += 1
    return sorted(agg.items(), key=lambda kv: (-kv[1]["sum"], -kv[1]["max"], kv[0]))
