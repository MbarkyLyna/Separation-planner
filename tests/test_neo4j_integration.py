"""Integration tests against a REAL Neo4j server. Skipped unless NEO4J_URI, NEO4J_USER and NEO4J_PASSWORD are set
(CI provides a neo4j service container; locally: `docker compose -f neo4j/docker-compose.yml up -d`, see README)."""
import os, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(ROOT / "src")]
from separation_planner.ingest import load_portfolio
from separation_planner.pipeline import analyse
from separation_planner.neo4j_io import graph_payload, push
ENV = [os.environ.get(k) for k in ("NEO4J_URI", "NEO4J_USER", "NEO4J_PASSWORD")]

@unittest.skipUnless(all(ENV), "NEO4J_URI / NEO4J_USER / NEO4J_PASSWORD not set")
class LiveNeo4j(unittest.TestCase):
    def setUp(self):
        from neo4j import GraphDatabase
        self.uri, self.user, self.pw = ENV; self.drv = GraphDatabase.driver(self.uri, auth=(self.user, self.pw)); self.drv.verify_connectivity()
        self.p = load_portfolio(ROOT / "data/portfolio"); self.res = analyse(self.p); self.pl = graph_payload(self.p, self.res["G"], self.res["seq"]["wave_of"])
    def tearDown(self): self.drv.close()
    def count(self, q):
        with self.drv.session() as s: return s.run(q).single()[0]
    def test_push_is_correct_and_idempotent(self):
        c1 = push(self.uri, self.user, self.pw, self.pl, batch=7, replace=True)
        G = self.res["G"]
        self.assertEqual(self.count("MATCH (a:Asset) RETURN count(a)"), G.number_of_nodes())
        self.assertEqual(self.count("MATCH (:Asset)-[r:DEPENDS_ON]->(:Asset) RETURN count(r)"), G.number_of_edges())
        self.assertEqual(self.count("MATCH (c:Contract) RETURN count(c)"), len(self.pl["contracts"]))
        self.assertEqual(self.count("MATCH (:Contract)-[r:COVERS]->(:Asset) RETURN count(r)"), len(self.pl["covers"]))
        w = self.res["seq"]["wave_of"]; n = next(iter(w))
        with self.drv.session() as s: self.assertEqual(s.run("MATCH (a:Asset {id:$i}) RETURN a.wave", i=n).single()[0], w[n])
        push(self.uri, self.user, self.pw, self.pl, batch=7)                      # second push must not duplicate anything
        self.assertEqual(self.count("MATCH (a:Asset) RETURN count(a)"), G.number_of_nodes())
        self.assertEqual(self.count("MATCH (:Asset)-[r:DEPENDS_ON]->(:Asset) RETURN count(r)"), G.number_of_edges())
        self.assertEqual(c1["edges"], G.number_of_edges())
    def test_dependency_direction_in_database(self):
        push(self.uri, self.user, self.pw, self.pl, replace=True)
        u, v, _ = next(iter(self.res["G"].edges(data=True)))
        self.assertEqual(self.count(f"MATCH (:Asset {{id:'{u}'}})-[r:DEPENDS_ON]->(:Asset {{id:'{v}'}}) RETURN count(r)"), 1)
        self.assertEqual(self.count(f"MATCH (:Asset {{id:'{v}'}})-[r:DEPENDS_ON]->(:Asset {{id:'{u}'}}) RETURN count(r)"), 0)

if __name__ == "__main__": unittest.main()
