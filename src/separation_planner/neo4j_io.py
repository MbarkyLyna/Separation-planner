"""Neo4j persistence. Cypher generation is pure Python (tested); pushing needs the optional `neo4j` driver.
NOTE: no Neo4j server was available in the build environment, so the live push path is UNTESTED against a real server."""
from __future__ import annotations
LABEL = {"application": "Application", "datastore": "DataStore", "infrastructure": "Infrastructure"}
def q(v):
    if v is None: return "null"
    if isinstance(v, bool): return "true" if v else "false"
    if isinstance(v, (int, float)): return repr(v)
    if isinstance(v, (list, tuple)): return "[" + ", ".join(q(x) for x in v) + "]"
    return "'" + str(v).replace("\\", "\\\\").replace("'", "\\'") + "'"

def cypher_export(p, G) -> str:
    L = ["// Separation Planner graph export (idempotent: MERGE-based)",
         "CREATE CONSTRAINT asset_id IF NOT EXISTS FOR (a:Asset) REQUIRE a.id IS UNIQUE;"]
    for n, d in G.nodes(data=True):
        props = {"id": n, **{k: v for k, v in d.items() if v is not None}}
        L.append(f"MERGE (a:Asset:{LABEL[d['kind']]} {{id: {q(n)}}}) SET a += {{{', '.join(f'{k}: {q(v)}' for k, v in props.items())}}};")
    for u, v, d in G.edges(data=True):
        L.append(f"MATCH (a:Asset {{id: {q(u)}}}), (b:Asset {{id: {q(v)}}}) MERGE (a)-[r:DEPENDS_ON]->(b) SET r.via = {q(sorted(d['types']))};")
    for c in p.tables["contracts"]:
        L.append(f"MERGE (c:Contract {{id: {q(c['contract_id'])}}}) SET c.vendor = {q(c.get('vendor'))}, c.assignable = {q(c.get('assignable'))}, c.change_of_control = {q(c.get('change_of_control'))}, c.annual_cost_keur = {q(c.get('annual_cost_keur'))};")
        for x in c.get("covers") or []:
            L.append(f"MATCH (c:Contract {{id: {q(c['contract_id'])}}}), (a:Asset {{id: {q(x)}}}) MERGE (c)-[:COVERS]->(a);")
    for t in p.tables["tsa_services"]:
        L.append(f"MERGE (t:TSAService {{id: {q(t['tsa_id'])}}}) SET t.name = {q(t.get('name'))}, t.term_months = {q(t.get('term_months'))}, t.monthly_cost_keur = {q(t.get('monthly_cost_keur'))};")
        for x in t.get("supports") or []:
            L.append(f"MATCH (t:TSAService {{id: {q(t['tsa_id'])}}}), (a:Asset {{id: {q(x)}}}) MERGE (t)-[:SUPPORTS]->(a);")
    return "\n".join(L) + "\n"

def write_wave_property_cypher(wave_of) -> str:
    return "\n".join(f"MATCH (a:Asset {{id: {q(n)}}}) SET a.wave = {w};" for n, w in sorted(wave_of.items())) + "\n"

def push(uri, user, password, statements: str):
    try: from neo4j import GraphDatabase
    except ImportError as e: raise RuntimeError("pip install neo4j to push to a database") from e
    drv = GraphDatabase.driver(uri, auth=(user, password))
    with drv.session() as s:
        for st in [x for x in statements.split(";\n") if x.strip() and not x.strip().startswith("//")]: s.run(st)
    drv.close()
