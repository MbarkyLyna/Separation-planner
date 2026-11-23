"""Layout- and language-robust portfolio ingestion.
Table detection and column mapping combine (1) multilingual header lexicon, (2) fuzzy cognate matching
(char-trigram Dice, stem bonus) and (3) CONTENT-based typing (does a column hold ids that exist in the
applications/infrastructure tables? is it a small enum? an integer in a plausible range?).
Mapping confidence is reported, unresolved enum labels are surfaced for an agent/human to resolve."""
from __future__ import annotations
import csv, pathlib, re
from dataclasses import dataclass, field
from .schema import TABLES, KIND, LEXICON, ENUM, REQUIRED
from .textutil import norm, tokens, phrase_sim, dice

TABLE_LEX = {
 "applications":["applications","application list","apps","anwendungen","applikationen","anwendungsportfolio","applications metier","aplicaciones"],
 "interfaces":["interfaces","interface list","schnittstellen","interfaz","interfaces applicatives"],
 "datastores":["datastores","data stores","databases","datenspeicher","datenbanken","bases donnees","almacenes datos"],
 "infrastructure":["infrastructure","infrastruktur","infraestructura","assets infra"],
 "contracts":["contracts","vertraege","contrats","contratos"],
 "tsa services":["tsa services","tsa","tsa leistungen","services tsa","servicios tsa"],
}
RANGE = {"criticality":(1,5),"eol_year":(2000,2100),"notice_months":(0,60),"term_months":(1,120)}

@dataclass
class MatchConfig:
    lexicon: bool = True      # header phrase lexicon (EN/DE/FR/ES)
    fuzzy: bool = True        # cognate matching for unseen languages
    content: bool = True      # content-based column typing
    name: str = "full"
    structure: bool = False   # + language-independent structural typing: uniqueness (name vs category), enum class count
PRESETS = {
 "M0_exact":   MatchConfig(False, False, False, "M0_exact"),
 "M1_lexicon": MatchConfig(True,  False, False, "M1_lexicon"),
 "M2_fuzzy":   MatchConfig(True,  True,  False, "M2_fuzzy"),
 "M3_full":    MatchConfig(True,  True,  True,  "M3_full"),
 "M4_structural": MatchConfig(True, True, True, "M4_structural", structure=True),
}

@dataclass
class Portfolio:
    tables: dict = field(default_factory=dict)
    report: dict = field(default_factory=dict)

# ---------------------------------------------------------------- reading
def read_table(path):
    text = pathlib.Path(path).read_text(encoding="utf-8-sig")
    first = text.splitlines()[0] if text else ""
    delim = max([",",";","\t","|"], key=lambda d: first.count(d))
    rows = list(csv.reader(text.splitlines(), delimiter=delim))
    return [h.strip() for h in rows[0]], [r + [""]*(len(rows[0])-len(r)) for r in rows[1:] if any(c.strip() for c in r)]

def parse_num(s):
    s = s.strip().replace(" ", "")
    if not s: return None
    if "," in s and "." in s: s = s.replace(".","").replace(",",".")
    elif "," in s: s = s.replace(",",".")
    try: return float(s)
    except ValueError: return None

def split_list(s): return [t for t in re.split(r"[;|/,\s]+", s.strip()) if t]

# ---------------------------------------------------------------- scoring
def header_score(header, canon, cfg):
    if not cfg.lexicon and not cfg.fuzzy:
        return 1.0 if norm(header).replace(" ","_") == canon else 0.0
    ht = tokens(header)
    phrases = LEXICON[canon] + [canon.replace("_"," ")]
    return max(phrase_sim(ht, tokens(p), cfg.fuzzy) for p in phrases)

EXPECT_CLASSES = {"scope": 3, "assignable": 3, "change_of_control": 2}
CATEGORY = {"domain", "type", "classification", "protocol"}
NAMEISH = {"name", "vendor"}

def content_compat(canon, vals, known, struct=False):
    vals = [v.strip() for v in vals if v.strip()]
    if not vals: return 0.5
    kind = KIND[canon]
    if kind.startswith("id"):
        return 1.0 if len(set(vals)) >= 0.95*len(vals) and all(" " not in v and len(v) <= 16 for v in vals) else 0.0
    if kind == "ref_app":   return sum(v in known["app"] for v in vals)/len(vals)
    if kind == "ref_infra": return sum(v in known["infra"] for v in vals)/len(vals)
    if kind in ("list_app","list_any"):
        pool = known["app"] if kind == "list_app" else known["app"]|known["infra"]|known["ds"]
        toks = [t for v in vals for t in split_list(v)]
        return sum(t in pool for t in toks)/len(toks) if toks else 0.0
    nums = [parse_num(v) for v in vals]
    allnum = all(n is not None for n in nums)
    if kind == "enum":
        base = 1.0 if (not allnum or canon in ("assignable","change_of_control")) and len(set(vals)) <= 6 else 0.2
        if struct and base == 1.0 and len(set(vals)) != EXPECT_CLASSES[canon]: base = 0.7 if len(set(vals)) < EXPECT_CLASSES[canon] else 0.4
        return base
    if kind == "int":
        if not allnum or any(n != int(n) for n in nums): return 0.0
        lo, hi = RANGE.get(canon, (-1e9, 1e9)); return 1.0 if all(lo <= n <= hi for n in nums) else 0.3
    if kind == "num": return 1.0 if allnum else 0.0
    if allnum: return 0.1
    if canon in ("name","domain","type","classification","protocol","vendor"):    # free text never holds id lists
        toks = [t for v in vals for t in split_list(v)]
        if toks and sum(t in (known["app"] | known["infra"] | known["ds"]) for t in toks)/len(toks) > 0.8: return 0.0
    if struct and len(vals) >= 5:
        ur = len(set(vals)) / len(vals)
        if canon in NAMEISH: return 0.2 + 0.8 * ur
        if canon in CATEGORY: return 0.2 + 0.8 * (1 - ur)
    return 0.5

def assign(scores, thr):
    """greedy 1-1 assignment of columns to canon names by descending score"""
    pairs = sorted(((s, i, c) for (i, c), s in scores.items()), reverse=True)
    out, used_i, used_c = {}, set(), set()
    for s, i, c in pairs:
        if s < thr: break
        if i in used_i or c in used_c: continue
        out[i] = (c, s); used_i.add(i); used_c.add(c)
    return out

def table_scores(header, cfg):
    sc = {(i, c): header_score(h, c, cfg) for i, h in enumerate(header) for c in ALLCOLS}
    return sc

ALLCOLS = sorted({c for cols in TABLES.values() for c in cols})

def file_table_score(stem, header, table, cfg):
    cols = TABLES[table]
    sc = {(i, c): header_score(h, c, cfg) for i, h in enumerate(header) for c in cols}
    a = assign(sc, 0.35)
    tot = sum(s for _, s in a.values())
    f1 = 2*tot/(len(cols)+len(header))
    if not cfg.lexicon and not cfg.fuzzy:
        return 1.0 if norm(stem).replace(" ","_") == table else 0.0
    name = max(phrase_sim(tokens(stem), tokens(p), cfg.fuzzy) for p in TABLE_LEX[table.replace("_"," ")])
    return 0.85*f1 + 0.15*name

# ---------------------------------------------------------------- enums
_ENUM_PHRASES = {c: {cls: sorted({norm(w) for w in txt.split()} | {norm(" ".join(txt.split()[i:i+2])) for i in range(len(txt.split())-1)})
                     for cls, txt in d.items()} for c, d in ENUM.items()}

def map_enum(canon, raw, cfg, overrides):
    key = norm(raw)
    if not key: return None
    if key in overrides.get(canon, {}): return overrides[canon][key]
    if not cfg.lexicon and not cfg.fuzzy:
        return key if key in ENUM[canon] else None
    for cls, phr in _ENUM_PHRASES[canon].items():
        if key in phr: return cls
    if cfg.fuzzy:
        best, bc = 0.0, None
        for cls, phr in _ENUM_PHRASES[canon].items():
            for p in phr:
                if min(len(p), len(key)) < 4: continue
                s = phrase_sim(tokens(key), tokens(p), True)
                if s > best: best, bc = s, cls
        if best >= 0.6: return bc
    return None

# ---------------------------------------------------------------- loader
def _known_ids(data, t2f, byname, cfg):
    known = {"app": set(), "infra": set(), "ds": set()}
    for t, idc, key in (("applications","app_id","app"),("infrastructure","infra_id","infra"),("datastores","ds_id","ds")):
        if t in t2f:
            h, rows = data[byname[t2f[t]]]
            sc = {(i, idc): header_score(x, idc, cfg) + (0.01 if rows and len({r[i] for r in rows}) == len(rows) else 0) for i, x in enumerate(h)}
            for i, (c, _) in assign(sc, 0.35).items(): known[key] |= {r[i].strip() for r in rows if r[i].strip()}
    return known

def _combined_scores(h, rows, cols, known, cfg):
    colvals = {i: [r[i] for r in rows] for i in range(len(h))}
    return {(i, c): (0.65*header_score(x, c, cfg) + 0.35*content_compat(c, colvals[i], known, cfg.structure)) if cfg.content else header_score(x, c, cfg)
            for i, x in enumerate(h) for c in cols}, colvals

def load_portfolio(path, cfg: MatchConfig | str = "M4_structural", overrides: dict | None = None) -> Portfolio:
    cfg = PRESETS[cfg] if isinstance(cfg, str) else cfg
    overrides = {c: {norm(k): v for k, v in m.items()} for c, m in (overrides or {}).items()}
    p = pathlib.Path(path)
    files = sorted(f for f in p.iterdir() if f.suffix.lower() in (".csv", ".tsv", ".txt")) if p.is_dir() else [p]
    data = {f: read_table(f) for f in files}
    byname = {f.name: f for f in files}
    # --- pass 1: file -> table by header evidence (+ file name)
    cand = sorted(((file_table_score(f.stem, h, t, cfg), f.name, t) for f, (h, _) in data.items() for t in TABLES), reverse=True)
    f2t, t2f, tmethod = {}, {}, {}
    for s_, fn, t in cand:
        if s_ < 0.30: break
        if fn in f2t or t in t2f: continue
        f2t[fn] = t; t2f[t] = fn; tmethod[t] = "header"
    known = _known_ids(data, t2f, byname, cfg)
    # --- pass 1b (structural): files whose headers gave no evidence are typed by their CONTENT against the ids already known
    if cfg.structure:
        for _ in range(2):
            rem_f = [f for f in files if f.name not in f2t]; rem_t = [t for t in TABLES if t not in t2f]
            c2 = []
            for f in rem_f:
                h, rows = data[f]
                for t in rem_t:
                    sc, _cv = _combined_scores(h, rows, TABLES[t], known, cfg)
                    tot = sum(sv for _, sv in assign(sc, 0.30).values())
                    c2.append((2*tot/(len(TABLES[t])+len(h)), f.name, t))
            for s_, fn, t in sorted(c2, reverse=True):
                if s_ < 0.12: break
                if fn in f2t or t in t2f: continue
                f2t[fn] = t; t2f[t] = fn; tmethod[t] = "content"
            known = _known_ids(data, t2f, byname, cfg)
    report = {"table_assignment": dict(t2f), "table_method": tmethod, "columns": [], "warnings": [], "unresolved": {}}
    for t, m in tmethod.items():
        if m == "content": report["warnings"].append(f"TABLE_TYPED_BY_CONTENT {t2f[t]} -> {t}")
    # --- pass 2: columns
    tables = {t: [] for t in TABLES}
    for t, fn in t2f.items():
        h, rows = data[byname[fn]]; cols = TABLES[t]
        sc, colvals = _combined_scores(h, rows, cols, known, cfg)
        a = assign(sc, 0.30 if cfg.content else 0.35)
        methods = {i: "header" if header_score(h[i], c, cfg) >= 0.3 else "content" for i, (c, _) in a.items()}
        if cfg.content and t == "interfaces":
            # provider/consumer are indistinguishable by content: never let content alone decide the DIRECTION
            for i in [i for i, (c, _) in a.items() if c in ("provider", "consumer") and methods[i] != "header"]: del a[i]; methods.pop(i)
            un = [i for i in range(len(h)) if i not in a and content_compat("provider", colvals[i], known) > 0.9]
            need = [c for c in ("provider", "consumer") if c not in {v[0] for v in a.values()}]
            if len(un) >= len(need) and need:
                if len(need) == 2:
                    a[un[0]] = ("provider", 0.30); a[un[1]] = ("consumer", 0.30)
                    methods[un[0]] = methods[un[1]] = "column-order (low confidence)"
                elif need == ["provider"] and any(v[0] == "consumer" for v in a.values()):
                    ci = [i for i, v in a.items() if v[0] == "consumer"][0]; pre = [i for i in un if i < ci]
                    if pre: a[pre[-1]] = ("provider", 0.30); methods[pre[-1]] = "column-order (low confidence)"
                elif need == ["consumer"] and any(v[0] == "provider" for v in a.values()):
                    pi = [i for i, v in a.items() if v[0] == "provider"][0]; post = [i for i in un if i > pi]
                    if post: a[post[0]] = ("consumer", 0.30); methods[post[0]] = "column-order (low confidence)"
        if cfg.structure:   # elimination: leftover columns <-> leftover canonical names, decided by content alone
            lc = [c for c in cols if c not in {v[0] for v in a.values()} and not (t == "interfaces" and c in ("provider", "consumer"))]
            li = [i for i in range(len(h)) if i not in a]
            sc2 = {(i, c): content_compat(c, colvals[i], known, True) for i in li for c in lc}
            for i, (c, s_) in assign(sc2, 0.45).items(): a[i] = (c, 0.35*s_); methods[i] = "elimination (content only)"
        for i, (c, s_) in sorted(a.items()):
            report["columns"].append({"table": t, "source": h[i], "canonical": c, "score": round(s_, 3), "method": methods[i]})
            if s_ < 0.5: report["warnings"].append(f"LOW_CONFIDENCE_MAPPING {t}.{h[i]} -> {c} ({s_:.2f}, {methods[i]})")
        miss = REQUIRED[t] - {v[0] for v in a.values()}
        if miss: report["warnings"].append(f"MISSING_REQUIRED_COLUMNS {t}: {sorted(miss)}")
        if t == "interfaces" and {"provider", "consumer"} - {v[0] for v in a.values()}:
            report["warnings"].append("INTERFACE_DIRECTION_UNRESOLVED: provider/consumer columns not identified")
        if any("column-order" in m for m in methods.values()):
            report["warnings"].append("INTERFACE_DIRECTION_BY_COLUMN_ORDER: provider assumed to precede consumer; CONFIRM before relying on the plan")
        for r in rows:
            row = {}
            for i, (c, _) in a.items():
                v = r[i].strip(); k = KIND[c]
                if k == "enum":
                    m = map_enum(c, v, cfg, overrides)
                    if m is None and v: report["unresolved"].setdefault(c, set()).add(norm(v))
                    row[c] = m
                elif k == "int": n = parse_num(v); row[c] = int(n) if n is not None else None
                elif k == "num": row[c] = parse_num(v)
                elif k in ("list_app","list_any"): row[c] = split_list(v)
                else: row[c] = v or None
            tables[t].append(row)
    report["unresolved"] = {c: sorted(v) for c, v in report["unresolved"].items()}
    for c, labs in report["unresolved"].items():
        report["warnings"].append(f"UNRESOLVED_ENUM {c}: {labs} -> resolve via overrides / set_enum_mapping")
    n = 0
    for a_ in tables["applications"]:                      # adjacency layout: applications.depends_on -> interfaces
        for prov in a_.get("depends_on") or []:
            n += 1; tables["interfaces"].append({"interface_id": f"ADJ{n:03d}", "provider": prov, "consumer": a_["app_id"], "protocol": "adjacency"})
    for r in tables["infrastructure"]: r["depends_on"] = r.get("depends_on") or []
    return Portfolio(tables, report)
