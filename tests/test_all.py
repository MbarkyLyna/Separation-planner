import json, os, pathlib, subprocess, sys, tempfile, unittest, datetime as dt
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "benchmarks")]
import networkx as nx
from separation_planner.ingest import load_portfolio
from separation_planner.pipeline import analyse, run, PortfolioNotReady
from separation_planner.engine import build_graph, scoped, sequence, check_constraints, dependency_map
from separation_planner.validate import validate
from separation_planner.planning import boundary_dependencies
from separation_planner.evaluate import evaluate
from separation_planner.neo4j_io import cypher_export, q
from variants import make_variant
DATA = ROOT / "data/portfolio"; REF = ROOT / "data/reference/expert_plan.yaml"

class Canonical(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.p = load_portfolio(DATA); cls.res = analyse(cls.p)
    def test_counts(self): self.assertEqual({t: len(r) for t, r in self.p.tables.items()}, {"applications": 30, "interfaces": 68, "datastores": 10, "infrastructure": 8, "contracts": 14, "tsa_services": 8})
    def test_validation_ok(self): self.assertTrue(validate(self.p)["ok"])
    def test_planted_cycles_found_exactly(self): self.assertEqual({tuple(c) for c in self.res["seq"]["sccs"]}, {("A01", "A25"), ("A13", "A14"), ("A29", "A30")})
    def test_zero_violations(self): self.assertEqual(self.res["violations"], [])
    def test_every_dependency_strictly_earlier(self):
        S, w, comp = self.res["S"], self.res["seq"]["wave_of"], self.res["seq"]["comp_of"]
        for u, v in S.edges():
            if comp[u] != comp[v]: self.assertLess(w[v], w[u], (u, v))
    def test_verifier_catches_tampering(self):
        w = dict(self.res["seq"]["wave_of"]); w["A06"] = 1
        self.assertTrue(any(v["type"] == "ORDER" for v in check_constraints(self.res["S"], w, self.res["seq"]["comp_of"])))
        w = dict(self.res["seq"]["wave_of"]); w["A25"] = 1
        self.assertTrue(any(v["type"] == "SCC_SPLIT" for v in check_constraints(self.res["S"], w, self.res["seq"]["comp_of"])))
    def test_wave_count_is_minimal(self):  # longest-path layering is optimal for strict ordering
        S = self.res["S"]; C = nx.condensation(S); self.assertEqual(len(self.res["seq"]["waves"]), nx.dag_longest_path_length(C) + 1)
    def test_capacity_cap(self):
        r = analyse(self.p, max_per_wave=5); self.assertEqual(r["violations"], [])
        sizes = [len(w["members"]) for w in r["seq"]["waves"]]; self.assertTrue(all(s <= 5 or any(w["clusters"] for w in r["seq"]["waves"]) for s in sizes))
        self.assertGreater(len(r["seq"]["waves"]), len(self.res["seq"]["waves"]))
    def test_retained_assets_out_of_sequence(self):
        for a in ("A15", "A16", "A22", "I07", "I08"): self.assertNotIn(a, self.res["seq"]["wave_of"])
    def test_boundary_forward_all_covered(self):
        fw = [b for b in self.res["boundary"] if b["direction"] == "forward"]; self.assertEqual({(b["from"], b["to"]) for b in fw}, {("A04", "A15"), ("A06", "A16"), ("A18", "A15")}); self.assertTrue(all(b["covered"] for b in fw))
    def test_tsa_gap_detected(self):
        st = {r["tsa_id"]: r["status"] for r in self.res["tsa"]["rows"]}; self.assertEqual(st["T08"], "GAP_EXTENSION_NEEDED"); self.assertEqual(st["T06"], "GAP_EXTENSION_NEEDED")
    def test_risk_register_sorted_and_scored(self):
        R = self.res["risks"]; self.assertTrue(all(r["score"] == r["likelihood"] * r["impact"] for r in R)); self.assertEqual([r["score"] for r in R], sorted((r["score"] for r in R), reverse=True))
        self.assertTrue(any(r["category"] == "Circular dependency" for r in R)); self.assertTrue(any(r["category"] == "Contract consent" for r in R))
    def test_dependency_map(self):
        m = dependency_map(self.res["G"], "A19", "downstream", 1); self.assertIn("A26", {x["id"] for x in m["depended_on_by"]})
    def test_evaluation_catches_reference_error(self):
        m = evaluate(self.res, REF); self.assertEqual(m["engine_constraint_violations"], 0)
        self.assertEqual([(v["asset"], v["depends_on"]) for v in m["expert_constraint_violations"]], [("A21", "A03")])
        self.assertGreater(m["kendall_tau_b_waves"], 0.8); self.assertEqual(m["scc"]["f1"], 1.0)
    def test_cypher(self):
        c = cypher_export(self.p, self.res["G"]); self.assertEqual(c.count("DEPENDS_ON"), self.res["G"].number_of_edges()); self.assertEqual(q("O'Brien"), "'O\\'Brien'")
    def test_deliverables(self):
        with tempfile.TemporaryDirectory() as d:
            _, res = run(DATA, d, start=dt.date(2027, 1, 11)); names = {p.name for p in pathlib.Path(d).iterdir()}
            self.assertTrue({"separation_plan.md", "cutover_runbook_draft.md", "tsa_exit_schedule.md", "risk_register.md", "risk_register.csv", "tsa_exit_schedule.csv"} <= names)
            self.assertIn("```mermaid", (pathlib.Path(d) / "separation_plan.md").read_text()); self.assertIn("Rollback for wave 9", (pathlib.Path(d) / "cutover_runbook_draft.md").read_text())

HEURISTIC_ACK = ["LOW_CONFIDENCE_MAPPING", "TABLE_TYPED_BY_CONTENT", "INTERFACE_DIRECTION_BY_COLUMN_ORDER"]   # what a human/agent confirms after reading the mapping report

class Ingestion(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.canon = analyse(load_portfolio(DATA))["seq"]["wave_of"]; cls.tmp = tempfile.TemporaryDirectory()
    @classmethod
    def tearDownClass(cls): cls.tmp.cleanup()
    def variant(self, lang, layout="standard"):
        d = pathlib.Path(self.tmp.name) / f"{lang}{layout}"; return d, make_variant(DATA, d, lang, layout)
    def test_dev_languages_zero_shot_identical(self):
        for lang in ("en", "de", "fr", "es"):
            d, _ = self.variant(lang); self.assertEqual(analyse(load_portfolio(d))["seq"]["wave_of"], self.canon, lang)
    def test_unseen_language_fails_closed_then_resolves(self):
        for lang in ("it", "nl", "pt", "sv"):
            d, t = self.variant(lang); p = load_portfolio(d)
            if p.report["unresolved"]:
                with self.assertRaises(PortfolioNotReady): analyse(p)
                ov = {c: {l: t["enum"][c][l] for l in labs} for c, labs in p.report["unresolved"].items()}
                p = load_portfolio(d, overrides=ov)
            if {"LOW_CONFIDENCE_MAPPING", "TABLE_TYPED_BY_CONTENT", "INTERFACE_DIRECTION_BY_COLUMN_ORDER"} & {w.split()[0].rstrip(":") for w in p.report["warnings"]}:
                with self.assertRaises(PortfolioNotReady): analyse(p)       # heuristic mappings never plan silently
            self.assertEqual(analyse(p, acknowledge=HEURISTIC_ACK)["seq"]["wave_of"], self.canon, lang)
    def test_adjacency_layout(self):
        d, t = self.variant("pt", "adjacency"); p = load_portfolio(d); ov = {c: {l: t["enum"][c][l] for l in labs} for c, labs in p.report["unresolved"].items()}
        self.assertEqual(analyse(load_portfolio(d, overrides=ov), acknowledge=HEURISTIC_ACK)["seq"]["wave_of"], self.canon)
    def test_interface_direction_never_flipped(self):
        canon = {(r["provider"], r["consumer"]) for r in load_portfolio(DATA).tables["interfaces"]}
        for lang in ("nl", "sv", "it", "pt"):
            d, _ = self.variant(lang); got = {(r["provider"], r["consumer"]) for r in load_portfolio(d).tables["interfaces"]}; self.assertEqual(got, canon, lang)
    def test_validation_flags_dangling(self):
        p = load_portfolio(DATA); p.tables["interfaces"].append({"interface_id": "X", "provider": "NOPE", "consumer": "A01"})
        self.assertFalse(validate(p)["ok"])
        with self.assertRaises(PortfolioNotReady): analyse(p)

class RealData(unittest.TestCase):
    def graph(self, name):
        s = json.loads((ROOT / f"data/real/{name}_snapshot.json").read_text()); G = nx.DiGraph(); G.add_nodes_from(s["nodes"]); G.add_edges_from(map(tuple, s["edges"])); return G
    def test_real_graphs(self):
        for name, expect_cycles in (("pypi_installed_graph", False), ("stdlib_import_graph", True)):
            G = self.graph(name); r = sequence(G); self.assertEqual(check_constraints(G, r["wave_of"], r["comp_of"]), [])
            self.assertEqual(bool(r["sccs"]), expect_cycles, name)
            C = nx.condensation(G); comp = C.graph["mapping"]; gen = {c: i for i, g in enumerate(nx.topological_generations(C.reverse(copy=False))) for c in g}
            from separation_planner.engine import layers
            lay, _, _ = layers(G); self.assertTrue(all(gen[comp[n]] == lay[n] for n in G))

class MCP(unittest.TestCase):
    def test_session(self):
        proc = subprocess.Popen([sys.executable, "-m", "separation_planner.mcp_server"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, cwd=ROOT, env={"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin", "SEPARATION_PLANNER_ROOTS": str(ROOT) + os.pathsep + tempfile.gettempdir()})
        n = [0]
        def rpc(m, p=None):
            n[0] += 1; proc.stdin.write(json.dumps({"jsonrpc": "2.0", "id": n[0], "method": m, "params": p or {}}) + "\n"); proc.stdin.flush(); return json.loads(proc.stdout.readline())
        def tool(name, **a):
            r = rpc("tools/call", {"name": name, "arguments": a})["result"]; return r["isError"], json.loads(r["content"][0]["text"]) if not r["isError"] else r["content"][0]["text"]
        try:
            self.assertEqual(rpc("initialize")["result"]["serverInfo"]["name"], "separation-planner")
            names = {t["name"] for t in rpc("tools/list")["result"]["tools"]}; self.assertTrue({"import_portfolio", "compute_waves", "find_cycles", "generate_deliverables", "evaluate_against_reference"} <= names)
            err, msg = tool("find_cycles"); self.assertTrue(err); self.assertIn("No portfolio loaded", msg)           # fails clearly before import
            err, out = tool("import_portfolio", path=str(DATA)); self.assertFalse(err); self.assertEqual(out["tables"]["applications"], 30)
            self.assertEqual(len(tool("find_cycles")[1]["sccs"]), 3); self.assertTrue(tool("check_constraints")[1]["ok"])
            self.assertEqual(len(tool("compute_waves")[1]["waves"]), 9); self.assertGreater(len(tool("compute_waves", max_assets_per_wave=4)[1]["waves"]), 9)
            self.assertIn("A26", {x["id"] for x in tool("get_dependency_map", asset="A19", direction="downstream", depth=1)[1]["depended_on_by"]})
            err, _ = tool("get_dependency_map", asset="ZZZ"); self.assertTrue(err)
            self.assertIn("scope", tool("list_assets", kind="application", scope="retain")[1]["items"][0]); self.assertEqual(rpc("nope")["error"]["code"], -32601)
            with tempfile.TemporaryDirectory() as d: self.assertIn("separation_plan.md", tool("generate_deliverables", out_dir=d)[1])
            self.assertEqual(tool("evaluate_against_reference", reference_path=str(REF))[1]["scc"]["f1"], 1.0)
            self.assertGreater(tool("export_cypher")[1]["statements"], 100)
        finally: proc.stdin.close(); proc.terminate(); proc.wait(); proc.stdout.close()

if __name__ == "__main__": unittest.main()
