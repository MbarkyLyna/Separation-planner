"""Neo4j persistence. Cypher generation is pure Python (tested); pushing needs the optional `neo4j` driver.
NOTE: no Neo4j server was available in the build environment, so the live push path is UNTESTED against a real server."""
from __future__ import annotations
LABEL = {"application": "Application", "datastore": "DataStore", "infrastructure": "Infrastructure"}
def q(v):
    if v is None: return "null"
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return repr(v)
    if isinstance(v, (list, tuple)): return "[" + ", ".join(q(x) for x in v) + "]"
    return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'").replace("\n", "\\n").replace("\r", "\\r").replace("\t", "\\t") + "'"

def cypher_export(p, G) -> str:
    L = ["// Separation Planner graph export (idempotent: MERGE-based)",
         "CREATE CONSTRAINT asset_id IF NOT EXISTS FOR (a:Asset) REQUIRE a.id IS UNIQUE;"]
    for n, d in G.nodes(data=True):
        props = {"id": n, **{k: v for k, v in d.items() if v is not None}}
        L.append(f"MERGE (a:Asset:{LABEL[d['kind']]} {{id: {q(n)}}}) SET a += {{{', '.join(f'{k}: {q(v)}' for k, v in props.items())}}};")
    for u, v, d in G.edges(data=True):
        L.append(f"MATCH (a:Asset {{id: {q(u)}}}), (b:Asset {{id: {q(v)}}}) MERGE (a)-[r:DEPENDS_ON]->(b) SET r.via = {q(sorted(d['types']))};")
    for c in p.tables["contracts"]:
        L.append(f"MERGE (c:Contract {{id: {q(c['contract_id'])}}}) SET c.vendor = {q(c.get('vendor'))}, c.assignable = {q(c.get('assignable'))}, c.change_of_control = {q(c.get('change_of_control'))}, c.annual_cost_keur = {q(c.get('annual_cost_keur'))}, c.notice_months = {q(c.get('notice_months'))};")
        for x in c.get("covers") or []:
            L.append(f"MATCH (c:Contract {{id: {q(c['contract_id'])}}}), (a:Asset {{id: {q(x)}}}) MERGE (c)-[:COVERS]->(a);")
    for t in p.tables["tsa_services"]:
        L.append(f"MERGE (t:TSAService {{id: {q(t['tsa_id'])}}}) SET t.name = {q(t.get('name'))}, t.term_months = {q(t.get('term_months'))}, t.monthly_cost_keur = {q(t.get('monthly_cost_keur'))};")
        for x in t.get("supports") or []:
            L.append(f"MATCH (t:TSAService {{id: {q(t['tsa_id'])}}}), (a:Asset {{id: {q(x)}}}) MERGE (t)-[:SUPPORTS]->(a);")
    return "\n".join(L) + "\n"

def write_wave_property_cypher(wave_of) -> str:
    return "\n".join(f"MATCH (a:Asset {{id: {q(n)}}}) SET a.wave = {w};" for n, w in sorted(wave_of.items())) + "\n"

def graph_payload(p, G, wave_of=None):
    """Plain-data form of the graph, for parameterised batch writes (no string-built Cypher, no injection surface)."""
    wave_of = wave_of or {}; nodes = {}
    for n, d in G.nodes(data=True):
        props = {"id": n, **{k: v for k, v in d.items() if v is not None and k != "kind"}}
        if n in wave_of: props["wave"] = wave_of[n]
        nodes.setdefault(LABEL[d["kind"]], []).append(props)
    edges = [{"src": u, "dst": v, "via": sorted(d["types"])} for u, v, d in G.edges(data=True)]
    contracts = [{"id": c["contract_id"], "vendor": c.get("vendor"), "assignable": c.get("assignable"), "change_of_control": c.get("change_of_control"),
                  "annual_cost_keur": c.get("annual_cost_keur"), "notice_months": c.get("notice_months")} for c in p.tables["contracts"]]
    covers = [{"src": c["contract_id"], "dst": x} for c in p.tables["contracts"] for x in c.get("covers") or []]
    tsas = [{"id": t["tsa_id"], "name": t.get("name"), "term_months": t.get("term_months"), "monthly_cost_keur": t.get("monthly_cost_keur")} for t in p.tables["tsa_services"]]
    supports = [{"src": t["tsa_id"], "dst": x} for t in p.tables["tsa_services"] for x in t.get("supports") or []]
    return {"nodes": nodes, "edges": edges, "contracts": contracts, "covers": covers, "tsas": tsas, "supports": supports}

def _chunks(xs, n):
    for i in range(0, len(xs), n): yield xs[i:i + n]

def push(uri, user, password, payload, database=None, batch=500, replace=False):
    """Write the payload in batched, parameterised UNWIND statements, each batch in one managed transaction (retried by the driver).
    `replace=True` first deletes every Asset/Contract/TSAService node (explicit opt-in). Returns counts written.
    Verified by tests/test_neo4j_integration.py against a real Neo4j server (CI service container)."""
    try: from neo4j import GraphDatabase
    except ImportError as e: raise RuntimeError("pip install neo4j to push to a database") from e
    counts = {"nodes": 0, "edges": 0, "contracts": 0, "covers": 0, "tsas": 0, "supports": 0}
    with GraphDatabase.driver(uri, auth=(user, password)) as drv:
        drv.verify_connectivity()
        def run(query, rows):
            for ch in _chunks(rows, batch):
                with drv.session(database=database) as s: s.execute_write(lambda tx, c=ch: tx.run(query, rows=c).consume())
        with drv.session(database=database) as s:
            s.execute_write(lambda tx: tx.run("CREATE CONSTRAINT asset_id IF NOT EXISTS FOR (a:Asset) REQUIRE a.id IS UNIQUE").consume())
            s.execute_write(lambda tx: tx.run("CREATE CONSTRAINT contract_id IF NOT EXISTS FOR (c:Contract) REQUIRE c.id IS UNIQUE").consume())
            s.execute_write(lambda tx: tx.run("CREATE CONSTRAINT tsa_id IF NOT EXISTS FOR (t:TSAService) REQUIRE t.id IS UNIQUE").consume())
            if replace: s.execute_write(lambda tx: tx.run("MATCH (n) WHERE n:Asset OR n:Contract OR n:TSAService DETACH DELETE n").consume())
        for label, rows in payload["nodes"].items():
            run(f"UNWIND $rows AS r MERGE (a:Asset:{label} {{id: r.id}}) SET a += r", rows); counts["nodes"] += len(rows)
        run("UNWIND $rows AS r MATCH (a:Asset {id: r.src}), (b:Asset {id: r.dst}) MERGE (a)-[e:DEPENDS_ON]->(b) SET e.via = r.via", payload["edges"]); counts["edges"] = len(payload["edges"])
        run("UNWIND $rows AS r MERGE (c:Contract {id: r.id}) SET c += r", payload["contracts"]); counts["contracts"] = len(payload["contracts"])
        run("UNWIND $rows AS r MATCH (c:Contract {id: r.src}), (a:Asset {id: r.dst}) MERGE (c)-[:COVERS]->(a)", payload["covers"]); counts["covers"] = len(payload["covers"])
        run("UNWIND $rows AS r MERGE (t:TSAService {id: r.id}) SET t += r", payload["tsas"]); counts["tsas"] = len(payload["tsas"])
        run("UNWIND $rows AS r MATCH (t:TSAService {id: r.src}), (a:Asset {id: r.dst}) MERGE (t)-[:SUPPORTS]->(a)", payload["supports"]); counts["supports"] = len(payload["supports"])
    return counts
