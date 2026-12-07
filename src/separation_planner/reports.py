"""Render the four deliverables from the analysis result using the templates that ship inside the Agent Skills."""
from __future__ import annotations
import csv, json, pathlib, re
from string import Template
from . import __version__
TEMPLATES = pathlib.Path(__file__).resolve().parent / "templates"      # shipped inside the wheel (package-data)
TPL = {"plan": ("separation-plan", "separation_plan.md"), "runbook": ("cutover-runbook", "cutover_runbook.md"),
       "tsa": ("tsa-exit-schedule", "tsa_exit_schedule.md"), "risk": ("risk-register", "risk_register.md")}
def tpl(k): return Template((TEMPLATES / TPL[k][1]).read_text(encoding="utf-8"))
def esc(c): return str(c).replace("\\", "\\\\").replace("|", "\\|").replace("\r", " ").replace("\n", " ")
def md_table(head, rows): return "\n".join(["| " + " | ".join(esc(h) for h in head) + " |", "|" + "|".join("---" for _ in head) + "|"] + ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows])
def nm(G, n): return f"{n} {G.nodes[n].get('name') or ''}".strip()

def render_plan(res, title):
    G, S, seq = res["G"], res["S"], res["seq"]; kinds = lambda ms: {k: sum(G.nodes[m]["kind"] == k for m in ms) for k in ("infrastructure", "datastore", "application")}
    rows = []
    for w in seq["waves"]:
        k = kinds(w["members"]); apps = [m for m in w["members"] if G.nodes[m]["kind"] == "application"]
        other = [m for m in w["members"] if G.nodes[m]["kind"] != "application"]
        rows.append([w["wave"], res["tsa"]["wave_dates"][w["wave"]], f"{k['infrastructure']}/{k['datastore']}/{k['application']}",
                     ", ".join(f"**{a}**" if G.nodes[a]["criticality"] >= 5 else a for a in apps) or "–", ", ".join(other) or "–",
                     "; ".join("+".join(c) for c in w["clusters"]) or "–"])
    waves_table = md_table(["Wave", "Cutover date", "Infra/Data/Apps", "Applications (bold = crit 5)", "Infra & datastores", "Joint-cutover clusters"], rows)
    lines = ["graph LR"]; mid = {n: f"N{i}" for i, n in enumerate(sorted(S.nodes))}     # Mermaid-safe ids, labels escaped
    ml = lambda x: re.sub(r'["<>\[\]{}|]', "'", str(x or ""))
    appw = {}
    for w in seq["waves"]:
        apps = [m for m in w["members"] if G.nodes[m]["kind"] == "application"]
        if apps:
            lines.append(f"  subgraph W{w['wave']}[\"Wave {w['wave']}\"]"); lines += [f"    {mid[a]}[\"{ml(a)} {ml((G.nodes[a]['name'] or '')[:22])}\"]" for a in apps]; lines.append("  end")
    for u, v in S.edges():
        if G.nodes[u]["kind"] == G.nodes[v]["kind"] == "application": lines.append(f"  {mid[v]} --> {mid[u]}")
    sccs = "\n".join(f"- **{'+'.join(c)}** (wave {seq['wave_of'][c[0]]}): " + "; ".join(nm(G, x) for x in c) for c in seq["sccs"]) or "None."
    viol = res["violations"]
    cons = (f"✅ **0 violations** across {S.number_of_edges()} in-scope dependency edges: every dependency lands in a strictly earlier wave, SCC members share a wave." if not viol
            else "❌ " + str(len(viol)) + " violations:\n" + md_table(["type", "detail"], [[v["type"], v] for v in viol]))
    bd = res["boundary"]
    boundary = md_table(["Direction", "From → To", "Via", "TSA cover"], [[b["direction"], f"{b['from']} → {b['to']}", ",".join(b["via"]),
              ("✅ " + ",".join(b["tsa_cover"])) if b["covered"] else ("❌ none" if b["direction"] == "forward" else "reverse TSA candidate")] for b in bd]) if bd else "None."
    nscc = len(seq["sccs"]); apps_in = sum(G.nodes[n]["kind"] == "application" for n in S)
    summary = (f"{len(S)} in-scope assets ({apps_in} applications) sequenced into **{len(seq['waves'])} waves**; {nscc} circular-dependency cluster(s) require joint cutover; "
               f"{sum(1 for b in bd if b['direction']=='forward' and not b['covered'])} uncovered forward boundary dependencies; top risk score {res['risks'][0]['score'] if res['risks'] else 0}.")
    method = ("Dependency graph (edge = *depends on*) built from applications, interfaces, datastores, infrastructure. Cycles collapsed via strongly connected components; "
              "waves are longest-path topological layers of the condensation, so wave(dependency) < wave(dependent) unless both are in one SCC. Retained (ParentCo) assets are outside the sequence and appear as boundary dependencies. "
              f"Wave capacity cap: {res['params'].get('max_per_wave') or 'none'}.")
    assumptions = ("- Wave duration is uniform; real durations depend on asset size and rehearsal results.\n- Shared assets are treated as *clone/partition* units, not moves.\n"
                   "- Interface direction: *provider* supplies data/service, *consumer* depends on it.\n- Contract, TSA and criticality fields are taken from the imported records as-is.\n"
                   + (f"- Ingestion warnings: {len(res['ingest_report']['warnings'])} (see ingest report).\n" if res.get("ingest_report") else ""))
    return tpl("plan").safe_substitute(title=title, generated=res["generated"], version=__version__, start=res["tsa"]["start"], wave_weeks=res["tsa"]["wave_weeks"],
        summary=summary, method=method, waves_table=waves_table, mermaid="\n".join(lines), sccs=sccs, constraints=cons, boundary=boundary, assumptions=assumptions)

STEPS = {
 "infrastructure": ["Provision NewCo landing zone / capacity and network routes", "Replicate configuration; validate connectivity from dependent assets", "Cut routing/DNS over; keep ParentCo path in standby for rollback window"],
 "datastore": ["Announce write freeze window to all consuming applications", "Run final delta copy; reconcile row counts and checksums (sign-off by data owner)", "Switch connection strings; keep source read-only for the rollback window"],
 "application": ["Deploy/clone NewCo instance; apply entity-specific configuration and certificates", "Repoint inbound/outbound interfaces (listed below); remove ParentCo-only integrations", "Run smoke + business-critical test set; obtain business-owner Go/No-Go", "Decommission or restrict ParentCo-side access after hypercare"],
}
def render_runbook(res, title):
    G, S, seq = res["G"], res["S"], res["seq"]; out = []
    for w in seq["waves"]:
        d = res["tsa"]["wave_dates"][w["wave"]]; ms = w["members"]
        out.append(f"## Wave {w['wave']} · cutover target {d}\n")
        pre = sorted({v for m in ms for v in S.successors(m) if seq["wave_of"][v] < w["wave"]})
        out.append(f"**Prerequisites:** waves < {w['wave']} signed off" + (f"; direct dependencies: {', '.join(pre)}" if pre else "; none (foundation wave)") + ".\n")
        if w["clusters"]: out.append("**⚠ Joint cutover groups (cannot be split):** " + "; ".join("+".join(c) for c in w["clusters"]) + "\n")
        out.append("**Timeline:** T-10d freeze interfaces · T-5d Go/No-Go #1 · T-1d dress rehearsal result review · T-0 cutover · T+1d..T+4w hypercare.\n")
        for kind in ("infrastructure", "datastore", "application"):
            for m in [x for x in ms if G.nodes[x]["kind"] == kind]:
                nd = G.nodes[m]; crit = nd.get("criticality")
                out.append(f"### {nm(G, m)}  _({kind}, scope {nd.get('scope')}, crit {crit})_")
                for i, s in enumerate(STEPS[kind], 1): out.append(f"{i}. {s}")
                if kind == "application":
                    ext = [f"{m}→{v} (retained: needs TSA/bridge)" for v in res["G"].successors(m) if res["G"].nodes[v].get("scope") == "retain"]
                    out.append(f"   - Interfaces to repoint (consumes from): {', '.join(sorted(v for _, v in res['G'].edges(m) if res['G'].nodes[v]['kind']=='application')) or 'none'}")
                    out.append(f"   - Consumers to notify: {', '.join(sorted(res['G'].predecessors(m))) or 'none'}")
                    if ext: out.append(f"   - Boundary: {'; '.join(ext)}")
                if crit and crit >= 5: out.append("   - **Critical asset:** mandatory rollback rehearsal and business-owner sign-off.")
                out.append("")
        out.append(f"**Rollback for wave {w['wave']}:** restore ParentCo routing/connection strings for every asset in this wave in reverse order; consumers in later waves are not started until this wave is stable.\n")
    return tpl("runbook").safe_substitute(title=title, waves_runbook="\n".join(out))

def render_tsa(res, title):
    t = res["tsa"]; rows = [[r["tsa_id"], r["name"], ",".join(r["supports"] or []), r["last_wave"] or "–", r["exit_date"] or "–", r["term_end"] or "–", r["status"],
                             r["months_delta"] if r["months_delta"] is not None else "–", r["cost_impact_keur"]] for r in t["rows"]]
    table = md_table(["TSA", "Service", "Supports", "Last wave", "Planned exit", "TSA term end", "Status", "Exit − term end (months)", "Cost impact kEUR"], rows)
    ext = sum(r["cost_impact_keur"] for r in t["rows"] if r["cost_impact_keur"] > 0); sav = -sum(r["cost_impact_keur"] for r in t["rows"] if r["cost_impact_keur"] < 0)
    tot = f"- Extension exposure: **{ext:.0f} kEUR**\n- Potential savings from shortening overhanging terms: **{sav:.0f} kEUR**\n- Services with a gap: {sum(r['status'].startswith('GAP') for r in t['rows'])} of {len(t['rows'])}"
    return tpl("tsa").safe_substitute(title=title, start=t["start"], wave_weeks=t["wave_weeks"], hypercare=t["hypercare_weeks"], table=table, totals=tot)

def render_risk(res, title):
    R = res["risks"]; levels = ["Critical", "High", "Medium", "Low"]
    heat = {}
    for r in R: heat[(r["likelihood"], r["impact"])] = heat.get((r["likelihood"], r["impact"]), 0) + 1
    hm = md_table(["L \\ I"] + [str(i) for i in range(1, 6)], [[l] + [heat.get((l, i), "") for i in range(1, 6)] for l in range(5, 0, -1)])
    assets = md_table(["Asset", "Σ score", "max", "# risks"], [[nm(res["G"], a), v["sum"], v["max"], v["n"]] for a, v in res["asset_ranking"][:10]])
    table = md_table(["ID", "Rating", "Score", "L×I", "Category", "Subjects", "Description", "Mitigation", "Owner"],
                     [[r["id"], r["rating"], r["score"], f"{r['likelihood']}×{r['impact']}", r["category"], ",".join(r["subjects"]), r["description"], r["mitigation"], r["owner"]] for r in R])
    return tpl("risk").safe_substitute(title=title, heatmap=hm, assets=assets, table=table)

def banner(res):
    pv = res.get("provenance") or {"source": "unspecified"}; src = pv.get("source")
    if src == "real": return ""
    why = {"demo": "DEMO / FICTIONAL data", "synthetic": "SYNTHETIC data", "unspecified": "UNSPECIFIED data source (no provenance.yaml)"}.get(src, str(src))
    return f"> ⚠ **DATA PROVENANCE: {why}.** {pv.get('description') or pv.get('note') or ''} Do not present as a client plan.\n\n"

def csv_safe(v):
    """Neutralise spreadsheet formula injection: text starting with = + - @ would execute when opened in Excel."""
    return "'" + v if isinstance(v, str) and v[:1] in ("=", "+", "-", "@") else v

def _csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(header)
        for r in rows: w.writerow([csv_safe(c) for c in r])

def write_all(res, out_dir, title=None):
    out = pathlib.Path(out_dir); out.mkdir(parents=True, exist_ok=True); files = {}
    title = title or (res.get("provenance") or {}).get("title") or "IT Separation Plan"
    for name, fn in (("separation_plan.md", render_plan), ("cutover_runbook_draft.md", render_runbook), ("tsa_exit_schedule.md", render_tsa), ("risk_register.md", render_risk)):
        (out / name).write_text(banner(res) + fn(res, title), encoding="utf-8"); files[name] = str(out / name)
    _csv(out / "tsa_exit_schedule.csv", ["tsa_id", "name", "supports", "last_wave", "exit_date", "term_end", "status", "months_delta", "cost_impact_keur"],
         [[r["tsa_id"], r["name"], ";".join(r["supports"] or []), r["last_wave"], r["exit_date"], r["term_end"], r["status"], r["months_delta"], r["cost_impact_keur"]] for r in res["tsa"]["rows"]])
    _csv(out / "risk_register.csv", ["id", "rating", "score", "likelihood", "impact", "category", "subjects", "description", "mitigation", "owner"],
         [[r["id"], r["rating"], r["score"], r["likelihood"], r["impact"], r["category"], ";".join(r["subjects"]), r["description"], r["mitigation"], r["owner"]] for r in res["risks"]])
    cl = {n: "+".join(c) for c in res["seq"]["sccs"] for n in c}
    _csv(out / "waves.csv", ["asset", "kind", "scope", "wave", "cluster"],
         [[n, res["G"].nodes[n]["kind"], res["G"].nodes[n]["scope"], wv, cl.get(n, "")] for n, wv in sorted(res["seq"]["wave_of"].items(), key=lambda x: (x[1], x[0]))])
    (out / "run_manifest.json").write_text(json.dumps({"generated": res["generated"], "version": __version__, "provenance": res.get("provenance"), "params": res["params"],
        "acknowledged_warnings": res.get("acknowledged_warnings"), "ingest_warnings": (res.get("ingest_report") or {}).get("warnings", []), "llm_resolutions": (res.get("ingest_report") or {}).get("llm_resolutions"),
        "violations": len(res["violations"]), "validation_counts": res["validation"]["counts"]}, indent=2, ensure_ascii=False), encoding="utf-8")
    files["run_manifest.json"] = str(out / "run_manifest.json")
    return files
