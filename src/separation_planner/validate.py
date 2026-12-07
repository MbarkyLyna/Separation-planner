"""Portfolio validation: referential integrity, enum completeness, plausibility."""
from collections import Counter
def validate(p):
    T = p.tables; issues = []
    def add(sev, code, msg, ref=None): issues.append({"severity": sev, "code": code, "message": msg, "ref": ref})
    if not T["applications"]: add("error", "EMPTY_PORTFOLIO", "no applications were imported; refusing to plan an empty portfolio")
    for rr in (getattr(p, "report", None) or {}).get("rejected_rows", []):
        add("error", "REJECTED_ROW", f"{rr['file']} line {rr['line']} ({rr['table']}): {rr['reason']}; row was dropped", None)
    apps = {a["app_id"] for a in T["applications"]}; infra = {i["infra_id"] for i in T["infrastructure"]}
    ds = {d["ds_id"] for d in T["datastores"]}; allids = apps | infra | ds
    for tname, key in (("applications","app_id"),("infrastructure","infra_id"),("datastores","ds_id")):
        for k, c in Counter(r[key] for r in T[tname] if r.get(key)).items():
            if c > 1: add("error", "DUPLICATE_ID", f"{tname}: id {k} appears {c}x", k)
    if len(allids) != len(apps)+len(infra)+len(ds): add("error", "ID_COLLISION", "ids overlap across applications/infrastructure/datastores")
    for a in T["applications"]:
        if a.get("scope") is None: add("error", "SCOPE_UNRESOLVED", f"{a['app_id']}: scope unresolved", a["app_id"])
        if a.get("hosting") and a["hosting"] not in infra: add("error", "DANGLING_HOSTING", f"{a['app_id']} hosted on unknown {a['hosting']}", a["app_id"])
        if a.get("criticality") is not None and not 1 <= a["criticality"] <= 5: add("warning", "CRITICALITY_RANGE", f"{a['app_id']} criticality {a['criticality']}", a["app_id"])
    for f in T["interfaces"]:
        for k in ("provider", "consumer"):
            if f.get(k) not in apps: add("error", "DANGLING_INTERFACE", f"interface {f.get('interface_id')}: {k} {f.get(k)!r} unknown", f.get("interface_id"))
        if f.get("provider") == f.get("consumer"): add("warning", "SELF_INTERFACE", f"{f.get('interface_id')} self-loop")
    pairs = Counter((f["provider"], f["consumer"]) for f in T["interfaces"])
    for pr, c in pairs.items():
        if c > 1: add("warning", "DUPLICATE_INTERFACE", f"{pr[0]}->{pr[1]} declared {c}x")
    for d in T["datastores"]:
        if d.get("owner") not in apps: add("error", "DANGLING_OWNER", f"{d['ds_id']} owner {d.get('owner')!r} unknown", d["ds_id"])
        if d.get("hosted_on") not in infra: add("error", "DANGLING_HOSTED_ON", f"{d['ds_id']} hosted_on {d.get('hosted_on')!r} unknown", d["ds_id"])
        for u in d.get("users") or []:
            if u not in apps: add("error", "DANGLING_USER", f"{d['ds_id']} user {u} unknown", d["ds_id"])
    for i in T["infrastructure"]:
        if i.get("scope") is None: add("error", "SCOPE_UNRESOLVED", f"{i['infra_id']}: scope unresolved", i["infra_id"])
        for dep in i.get("depends_on") or []:
            if dep not in infra: add("error", "DANGLING_INFRA_DEP", f"{i['infra_id']} depends on unknown {dep}", i["infra_id"])
    for c in T["contracts"]:
        for x in c.get("covers") or []:
            if x not in allids: add("error", "DANGLING_COVERS", f"contract {c['contract_id']} covers unknown {x}", c["contract_id"])
        if c.get("assignable") is None: add("warning", "ASSIGNABLE_UNRESOLVED", f"contract {c['contract_id']} assignability unresolved", c["contract_id"])
    for t in T["tsa_services"]:
        for x in t.get("supports") or []:
            if x not in allids: add("error", "DANGLING_SUPPORTS", f"TSA {t['tsa_id']} supports unknown {x}", t["tsa_id"])
        if not t.get("term_months"): add("warning", "TSA_TERM_MISSING", f"TSA {t['tsa_id']} has no term", t["tsa_id"])
    covered = {x for c in T["contracts"] for x in (c.get("covers") or [])}
    for a in T["applications"]:
        if a.get("scope") in ("carve", "shared") and (a.get("criticality") or 0) >= 4 and a["app_id"] not in covered:
            add("info", "NO_CONTRACT", f"{a['app_id']} (crit {a['criticality']}) not covered by any contract record", a["app_id"])
    lower = {}
    for x in allids: lower.setdefault(x.lower(), []).append(x)
    for i in issues:
        if i["code"].startswith("DANGLING"):
            import re
            for tok in re.findall(r"'([^']+)'|unknown (\S+)|user (\S+) unknown|(\S+) unknown", i["message"]):
                t = next((x for x in tok if x), None)
                if t and t not in allids and t.lower() in lower: i["message"] += f" (did you mean {lower[t.lower()]}? ids are case-sensitive)"; break
    ok = not any(i["severity"] == "error" for i in issues)
    return {"ok": ok, "counts": dict(Counter(i["severity"] for i in issues)), "issues": issues}
