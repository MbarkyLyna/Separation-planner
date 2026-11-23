// After loading graph.cypher (python -m separation_planner.cli cypher; then paste or use cypher-shell -f)
// 1. Everything an asset needs (transitive, upstream)
MATCH (a:Asset {id: 'A19'})-[:DEPENDS_ON*1..]->(d:Asset) RETURN DISTINCT d.id, d.name ORDER BY d.id;
// 2. Blast radius: everything that breaks if an asset is unavailable (downstream)
MATCH (d:Asset)-[:DEPENDS_ON*1..]->(a:Asset {id: 'A26'}) RETURN DISTINCT d.id, d.name ORDER BY d.id;
// 3. Circular dependencies, pure Cypher (small graphs): 2-5 hop cycles among in-scope assets
MATCH p = (a:Asset)-[:DEPENDS_ON*2..5]->(a) WHERE a.scope IN ['carve','shared'] RETURN DISTINCT [n IN nodes(p) | n.id] AS cycle LIMIT 50;
// 4. Strongly connected components with GDS (scales): requires the graph-data-science plugin
CALL gds.graph.project('dep', 'Asset', {DEPENDS_ON: {orientation: 'NATURAL'}});
CALL gds.scc.stream('dep') YIELD nodeId, componentId
WITH componentId, collect(gds.util.asNode(nodeId).id) AS members WHERE size(members) > 1 RETURN componentId, members;
// 5. Dependencies crossing the ParentCo/NewCo boundary
MATCH (a:Asset)-[r:DEPENDS_ON]->(b:Asset) WHERE a.scope IN ['carve','shared'] AND b.scope = 'retain' RETURN a.id, b.id, r.via;
// 6. Wave plan (after the cypher export wrote a.wave)
MATCH (a:Asset:Application) WHERE a.wave IS NOT NULL RETURN a.wave AS wave, collect(a.id) AS apps ORDER BY wave;
// 7. Vendor-consent exposure by wave
MATCH (c:Contract)-[:COVERS]->(a:Asset) WHERE c.assignable <> 'yes' OR c.change_of_control = 'yes'
RETURN a.wave AS wave, collect(DISTINCT c.vendor) AS vendors ORDER BY wave;
