"""Layout- and language-robust portfolio ingestion.
Table detection and column mapping combine (1) multilingual header lexicon, (2) fuzzy cognate matching
(char-trigram Dice, stem bonus) and (3) CONTENT-based typing (does a column hold ids that exist in the
applications/infrastructure tables? is it a small enum? an integer in a plausible range?).
Mapping confidence is reported, unresolved enum labels are surfaced for an agent/human to resolve."""
from __future__ import annotations
import csv, io, pathlib, re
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

PROVENANCE_SOURCES = ("real", "demo", "synthetic", "unspecified")
def _read_provenance(folder):
    """Optional provenance.yaml next to the CSVs: {source: real|demo|synthetic, description, owner, extracted_on}.
    Deliverables carry this forward so demo/fictional data can never be mistaken for a client portfolio."""
    f = pathlib.Path(folder) / "provenance.yaml"
    if not f.exists(): return {"source": "unspecified", "note": "no provenance.yaml next to the data"}
    import yaml
    d = yaml.safe_load(f.read_text(encoding="utf-8")) or {}
    if d.get("source") not in PROVENANCE_SOURCES: raise IngestError(f"{f}: source must be one of {PROVENANCE_SOURCES}")
    return d

@dataclass
class Portfolio:
    tables: dict = field(default_factory=dict)
    report: dict = field(default_factory=dict)

# ---------------------------------------------------------------- reading
class IngestError(ValueError):
    """Raised for input that cannot be read safely (empty file, unreadable encoding, no header)."""

def _decode(raw: bytes, path):
    """UTF-8 (with/without BOM) first; cp1252 is the usual Excel export and is accepted with a flag, never silently mangled."""
    try: return raw.decode("utf-8-sig"), "utf-8"
    except UnicodeDecodeError: pass
    try: return raw.decode("cp1252"), "cp1252"
    except UnicodeDecodeError as e: raise IngestError(f"{path}: not valid UTF-8 or cp1252 text ({e})") from e

def read_table(path, notes: list | None = None):
    """Return (header, rows). Uses a real CSV parser over the whole text, so quoted newlines/delimiters survive."""
    path = pathlib.Path(path)
    text, enc = _decode(path.read_bytes(), path)
    if enc != "utf-8" and notes is not None: notes.append(f"ENCODING_FALLBACK {path.name}: decoded as {enc}")
    if not text.strip(): raise IngestError(f"{path.name}: file is empty")
    try: delim = csv.Sniffer().sniff(text[:8192], delimiters=",;\t|").delimiter
    except csv.Error:
        first = text.splitlines()[0]; delim = max([",", ";", "\t", "|"], key=first.count)
    rows = [r for r in csv.reader(io.StringIO(text, newline=""), delimiter=delim)]
    rows = [r for r in rows if any(c.strip() for c in r)]
    if not rows: raise IngestError(f"{path.name}: no header row")
    header = [h.strip() for h in rows[0]]
    width = len(header); body = []
    for n, r in enumerate(rows[1:], start=2):
        if len(r) > width and any(c.strip() for c in r[width:]):
            raise IngestError(f"{path.name} line {n}: {len(r)} fields but header has {width}")
        body.append((r + [""] * width)[:width])
    return header, body

def parse_num(s):
    """Locale-aware number parser that REFUSES ambiguity instead of guessing.
    '2,5' / '2.5' are decimals; '1.234,5' / '1,234.5' have an unambiguous decimal mark; '2.400' and '1,800'
    (a lone separator followed by exactly three digits) are ambiguous (decimal vs thousands) and return None."""
    s = s.strip().replace(" ", "").replace("\u00a0", "")
    if not s: return None
    neg = s.startswith("-"); s = s.lstrip("+-")
    if not s: return None
    if "," in s and "." in s:
        dec = "," if s.rfind(",") > s.rfind(".") else "."
        s = s.replace("." if dec == "," else ",", "").replace(dec, ".")
    elif "," in s or "." in s:
        sep = "," if "," in s else "."
        parts = s.split(sep)
        if len(parts) > 2:                        # 1.234.567 / 1,234,567 -> thousands grouping
            if not all(len(x) == 3 for x in parts[1:]): return None
            s = "".join(parts)
        elif len(parts[1]) == 3 and parts[0] not in ("", "0"): return None   # ambiguous: refuse
        else: s = parts[0] + "." + parts[1]
    try: v = float(s)
    except ValueError: return None
    return -v if neg else v

def clean_id(v):
    """Identifiers: trim and collapse inner whitespace. Case is preserved (ids are case-sensitive) and mismatches are flagged by validation."""
    return re.sub(r"\s+", " ", v.strip())

def split_list(s): return [clean_id(t) for t in re.split(r"[;|/,\s]+", s.strip()) if t.strip()]

# ---------------------------------------------------------------- scoring
def header_score(header, canon):
    ht = tokens(header)
    phrases = LEXICON[canon] + [canon.replace("_"," ")]
    return max(phrase_sim(ht, tokens(p), True) for p in phrases)

EXPECT_CLASSES = {"scope": 3, "assignable": 3, "change_of_control": 2}
CATEGORY = {"domain", "type", "classification", "protocol"}
NAMEISH = {"name", "vendor"}

def content_compat(canon, vals, known, struct=False):
    vals = [v.strip() for v in vals if v.strip()]
    if not vals: return 0.5
    kind = KIND[canon]
    if kind.startswith("id"):
        return 1.0 if len(set(vals)) >= 0.95*len(vals) and all(" " not in v and len(v) <= 16 for v in vals) else 0.0
    if kind == "ref_app":   return sum(clean_id(v) in known["app"] for v in vals)/len(vals)
    if kind == "ref_infra": return sum(clean_id(v) in known["infra"] for v in vals)/len(vals)
    if kind in ("list_app","list_any"):
        pool = known["app"] if kind == "list_app" else known["_all"]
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
        if toks and sum(t in known["_all"] for t in toks)/len(toks) > 0.8: return 0.0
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

ALLCOLS = sorted({c for cols in TABLES.values() for c in cols})

def file_table_score(stem, header, table):
    cols = TABLES[table]
    sc = {(i, c): header_score(h, c) for i, h in enumerate(header) for c in cols}
    a = assign(sc, 0.35)
    tot = sum(s for _, s in a.values())
    f1 = 2*tot/(len(cols)+len(header))
    name = max(phrase_sim(tokens(stem), tokens(p), True) for p in TABLE_LEX[table.replace("_"," ")])
    return 0.85*f1 + 0.15*name

# ---------------------------------------------------------------- enums
_ENUM_PHRASES = {c: {cls: sorted({norm(w) for w in txt.split()} | {norm(" ".join(txt.split()[i:i+2])) for i in range(len(txt.split())-1)})
                     for cls, txt in d.items()} for c, d in ENUM.items()}

def map_enum(canon, raw, overrides):
    key = norm(raw)
    if not key: return None
    if key in overrides.get(canon, {}): return overrides[canon][key]
    for cls, phr in _ENUM_PHRASES[canon].items():
        if key in phr: return cls
    best, bc = 0.0, None
    for cls, phr in _ENUM_PHRASES[canon].items():
        for p in phr:
            if min(len(p), len(key)) < 4: continue
            s = phrase_sim(tokens(key), tokens(p), True)
            if s > best: best, bc = s, cls
    if best >= 0.6: return bc
    return None

# ---------------------------------------------------------------- loader
def _known_ids(data, t2f, byname):
    known = {"app": set(), "infra": set(), "ds": set(), "_all": set()}
    for t, idc, key in (("applications","app_id","app"),("infrastructure","infra_id","infra"),("datastores","ds_id","ds")):
        if t in t2f:
            h, rows = data[byname[t2f[t]]]
            sc = {(i, idc): header_score(x, idc) + (0.01 if rows and len({r[i] for r in rows}) == len(rows) else 0) for i, x in enumerate(h)}
            for i, (c, _) in assign(sc, 0.35).items(): known[key] |= {clean_id(r[i]) for r in rows if r[i].strip()}
    known["_all"] = known["app"] | known["infra"] | known["ds"]
    return known

def _combined_scores(h, rows, cols, known):
    colvals = {i: [r[i] for r in rows] for i in range(len(h))}
    return {(i, c): 0.65*header_score(x, c) + 0.35*content_compat(c, colvals[i], known, True)
            for i, x in enumerate(h) for c in cols}, colvals

def load_portfolio(path, overrides: dict | None = None) -> Portfolio:
    overrides = {c: {norm(k): v for k, v in m.items()} for c, m in (overrides or {}).items()}
    p = pathlib.Path(path)
    files = sorted(f for f in p.iterdir() if f.suffix.lower() in (".csv", ".tsv", ".txt")) if p.is_dir() else [p]
    notes: list = []
    data = {f: read_table(f, notes) for f in files}
    byname = {f.name: f for f in files}
    # --- pass 1: file -> table by header evidence (+ file name)
    cand = sorted(((file_table_score(f.stem, h, t), f.name, t) for f, (h, _) in data.items() for t in TABLES), reverse=True)
    f2t, t2f, tmethod = {}, {}, {}
    for s_, fn, t in cand:
        if s_ < 0.30: break
        if fn in f2t or t in t2f: continue
        f2t[fn] = t; t2f[t] = fn; tmethod[t] = "header"
    known = _known_ids(data, t2f, byname)
    # --- pass 1b (structural): files whose headers gave no evidence are typed by their CONTENT against the ids already known
    for _ in range(2):
        rem_f = [f for f in files if f.name not in f2t]; rem_t = [t for t in TABLES if t not in t2f]
        c2 = []
        for f in rem_f:
            h, rows = data[f]
            for t in rem_t:
                sc, _cv = _combined_scores(h, rows, TABLES[t], known)
                tot = sum(sv for _, sv in assign(sc, 0.30).values())
                c2.append((2*tot/(len(TABLES[t])+len(h)), f.name, t))
        for s_, fn, t in sorted(c2, reverse=True):
            if s_ < 0.12: break
            if fn in f2t or t in t2f: continue
            f2t[fn] = t; t2f[t] = fn; tmethod[t] = "content"
        known = _known_ids(data, t2f, byname)
    report = {"table_assignment": dict(t2f), "table_method": tmethod, "columns": [], "warnings": list(notes), "unresolved": {}, "rejected_rows": [], "unassigned_files": []}
    report["provenance"] = _read_provenance(p if p.is_dir() else p.parent)
    for f in files:
        if f.name not in f2t:
            report["unassigned_files"].append(f.name); report["warnings"].append(f"UNASSIGNED_FILE {f.name}: could not be matched to any portfolio table and was IGNORED")
    for t, m in tmethod.items():
        if m == "content": report["warnings"].append(f"TABLE_TYPED_BY_CONTENT {t2f[t]} -> {t}")
    # --- pass 2: columns
    tables = {t: [] for t in TABLES}
    for t, fn in t2f.items():
        h, rows = data[byname[fn]]; cols = TABLES[t]
        sc, colvals = _combined_scores(h, rows, cols, known)
        a = assign(sc, 0.30)
        methods = {i: "header" if header_score(h[i], c) >= 0.3 else "content" for i, (c, _) in a.items()}
        if t == "interfaces":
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
        keycol = {"applications": "app_id", "infrastructure": "infra_id", "datastores": "ds_id", "interfaces": "interface_id",
                  "contracts": "contract_id", "tsa_services": "tsa_id"}[t]
        badnum: dict = {}
        for lineno, r in enumerate(rows, start=2):
            row = {}
            for i, (c, _) in a.items():
                v = r[i].strip(); k = KIND[c]
                if k == "enum":
                    m = map_enum(c, v, overrides)
                    if m is None and v: report["unresolved"].setdefault(c, set()).add(norm(v))
                    row[c] = m
                elif k in ("int", "num"):
                    n = parse_num(v)
                    if v and (n is None or (k == "int" and n != int(n))):
                        badnum.setdefault(c, []).append(f"line {lineno}: {v!r}"); n = None
                    row[c] = int(n) if (n is not None and k == "int") else n
                elif k in ("list_app", "list_any"): row[c] = split_list(v)
                elif k.startswith("id") or k.startswith("ref"): row[c] = clean_id(v) or None
                else: row[c] = v or None
            if keycol in {v[0] for v in a.values()} and not row.get(keycol):
                report["rejected_rows"].append({"table": t, "file": fn, "line": lineno, "reason": f"blank {keycol}"}); continue
            tables[t].append(row)
        for c, ex in badnum.items():
            report["warnings"].append(f"UNPARSEABLE_NUMBER {t}.{c}: {len(ex)} value(s) not read (ambiguous or non-numeric), e.g. {ex[:3]}")
    report["unresolved"] = {c: sorted(v) for c, v in report["unresolved"].items()}
    for c, labs in report["unresolved"].items():
        report["warnings"].append(f"UNRESOLVED_ENUM {c}: {labs} -> resolve via overrides / set_enum_mapping")
    n = 0
    for a_ in tables["applications"]:                      # adjacency layout: applications.depends_on -> interfaces
        for prov in a_.get("depends_on") or []:
            n += 1; tables["interfaces"].append({"interface_id": f"ADJ{n:03d}", "provider": prov, "consumer": a_["app_id"], "protocol": "adjacency"})
    for r in tables["infrastructure"]: r["depends_on"] = r.get("depends_on") or []
    return Portfolio(tables, report)

# Warning codes that mean "the plan could be silently wrong". analyse() refuses to plan while any is present
# unless the caller explicitly acknowledges that code (after a human/agent has confirmed it).
BLOCKING_WARNINGS = frozenset({"INTERFACE_DIRECTION_BY_COLUMN_ORDER", "INTERFACE_DIRECTION_UNRESOLVED", "LOW_CONFIDENCE_MAPPING",
                               "TABLE_TYPED_BY_CONTENT", "MISSING_REQUIRED_COLUMNS", "UNPARSEABLE_NUMBER", "UNASSIGNED_FILE", "UNRESOLVED_ENUM", "LLM_RESOLVED_ENUM"})
def blocking_warnings(report) -> dict:
    out: dict = {}
    for w in report.get("warnings", []):
        code = w.split(" ", 1)[0].rstrip(":")
        if code in BLOCKING_WARNINGS: out.setdefault(code, []).append(w)
    return out
