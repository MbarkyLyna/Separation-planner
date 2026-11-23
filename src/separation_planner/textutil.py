import re, unicodedata
def norm(s):
    s = unicodedata.normalize("NFKD", str(s)); s = "".join(c for c in s if not unicodedata.combining(c))
    s = s.replace("ß","ss")
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", s)
    return re.sub(r"[^a-z0-9]+"," ",s.lower()).strip()
def tokens(s): return norm(s).split()
def trigrams(t):
    t = f"^{t}$"; return {t[i:i+3] for i in range(max(1,len(t)-2))}
def dice(a, b):
    if a == b: return 1.0
    A, B = trigrams(a), trigrams(b)
    return 2*len(A & B)/(len(A)+len(B))
def tok_sim(a, b, fuzzy, thr=0.55):
    if a == b: return 1.0
    if not fuzzy or min(len(a),len(b)) < 4: return 0.0
    d = dice(a, b)
    if a[:4] == b[:4]: d = min(1.0, d + 0.15)   # shared stem bonus: cognates
    return d if d >= thr else 0.0
def phrase_sim(htoks, ptoks, fuzzy):
    """soft F1 between header tokens and phrase tokens"""
    if not htoks or not ptoks: return 0.0
    rec = sum(max(tok_sim(p,h,fuzzy) for h in htoks) for p in ptoks)/len(ptoks)
    pre = sum(max(tok_sim(h,p,fuzzy) for p in ptoks) for h in htoks)/len(htoks)
    return 0.0 if rec+pre == 0 else 2*rec*pre/(rec+pre)
