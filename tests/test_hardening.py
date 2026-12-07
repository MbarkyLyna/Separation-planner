"""Regression tests for the robustness fixes: every test reproduces a defect found in the v1.0 review."""
import csv, datetime as dt, json, os, pathlib, random, shutil, subprocess, sys, tempfile, time, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src")]
from separation_planner import mcp_server as M
from separation_planner.ingest import IngestError, blocking_warnings, load_portfolio, parse_num
from separation_planner.pipeline import PortfolioNotReady, analyse
from separation_planner.engine import check_constraints, sequence
from separation_planner.reports import md_table, csv_safe, write_all
from separation_planner.neo4j_io import graph_payload, q
from separation_planner.validate import validate
DATA = ROOT / "data/portfolio"

def mk(files):
    d = pathlib.Path(tempfile.mkdtemp())
    for n, c in files.items(): (d / n).write_bytes(c if isinstance(c, bytes) else c.encode("utf-8"))
    return d
APPS = "app_id,name,scope,criticality\n"

class InputHandling(unittest.TestCase):
    def test_empty_file_is_a_clear_error(self):
        with self.assertRaises(IngestError): load_portfolio(mk({"applications.csv": ""}))
    def test_quoted_newline_and_delimiter_preserved(self):
        p = load_portfolio(mk({"applications.csv": 'app_id,name,scope\nA1,"two\nlines, with comma",carve\n'}))
        self.assertEqual(p.tables["applications"][0]["name"], "two\nlines, with comma")
    def test_cp1252_decoded_and_flagged(self):
        p = load_portfolio(mk({"applications.csv": "app_id,name,scope\nA1,Café,carve\n".encode("cp1252")}))
        self.assertEqual(p.tables["applications"][0]["name"], "Café"); self.assertTrue(any(w.startswith("ENCODING_FALLBACK") for w in p.report["warnings"]))
    def test_undecodable_bytes_rejected(self):
        with self.assertRaises(IngestError): load_portfolio(mk({"applications.csv": b"app_id,name\nA1,\x81\x8d\x8f\x90\n"}))
    def test_numbers_never_guessed(self):
        self.assertEqual([parse_num(x) for x in ("2,5", "2.5", "1.234,5", "1,234.5", "1.234.567", "0.500", "-3")], [2.5, 2.5, 1234.5, 1234.5, 1234567.0, 0.5, -3.0])
        for amb in ("2.400", "1,800", "1.23.4", "abc"): self.assertIsNone(parse_num(amb), amb)
    def test_ambiguous_number_blocks_planning(self):
        d = mk({"applications.csv": APPS + "A1,x,carve,3\n", "contracts.csv": "contract_id,vendor,covers,assignable,change_of_control,annual_cost_keur,notice_months\nK1,V,A1,yes,no,\"2.400\",6\n"})
        p = load_portfolio(d); self.assertIn("UNPARSEABLE_NUMBER", blocking_warnings(p.report))
        with self.assertRaises(PortfolioNotReady): analyse(p)
        self.assertTrue(analyse(p, acknowledge=["UNPARSEABLE_NUMBER"])["seq"]["waves"])
    def test_blank_id_row_rejected_not_crashing(self):
        p = load_portfolio(mk({"applications.csv": APPS + ",ghost,carve,3\nA2,y,carve,3\n"}))
        self.assertEqual(len(p.report["rejected_rows"]), 1)
        with self.assertRaises(PortfolioNotReady) as cm: analyse(p)
        self.assertIn("REJECTED_ROW", str(cm.exception))
    def test_empty_portfolio_refused(self):
        with self.assertRaises(PortfolioNotReady): analyse(load_portfolio(mk({"applications.csv": "app_id,name,scope\n"})))
    def test_whitespace_in_ids_normalised_and_case_hint(self):
        d = mk({"applications.csv": APPS + "A01,x,carve,3\nA02,y,carve,3\n", "interfaces.csv": "interface_id,provider,consumer,protocol\nF1, A01 ,A02,x\nF2,a01,A02,x\n"})
        v = validate(load_portfolio(d)); msgs = [i["message"] for i in v["issues"]]
        self.assertEqual(len(msgs), 1); self.assertIn("did you mean ['A01']", msgs[0])
    def test_stray_file_never_slips_into_a_plan_silently(self):
        d = mk({"applications.csv": APPS + "A1,x,carve,3\n", "notes.csv": "foo,bar\n1,2\n"})
        p = load_portfolio(d); codes = set(blocking_warnings(p.report))
        self.assertTrue(codes & {"UNASSIGNED_FILE", "TABLE_TYPED_BY_CONTENT"}, codes)       # either ignored-with-warning or typed-by-content-with-warning
        with self.assertRaises(PortfolioNotReady): analyse(p)

class FailClosed(unittest.TestCase):
    def test_direction_by_column_order_requires_confirmation(self):
        d = mk({"applications.csv": APPS + "A1,x,carve,3\nA2,y,carve,3\n", "interfaces.csv": "id;col_a;col_b\nF1;A1;A2\n"})
        p = load_portfolio(d); self.assertIn("INTERFACE_DIRECTION_BY_COLUMN_ORDER", blocking_warnings(p.report))
        with self.assertRaises(PortfolioNotReady): analyse(p)
        with self.assertRaises(PortfolioNotReady): analyse(p, acknowledge=["INTERFACE_DIRECTION_BY_COLUMN_ORDER"])     # the low-confidence mapping is a separate thing to confirm
        r = analyse(p, acknowledge=["INTERFACE_DIRECTION_BY_COLUMN_ORDER", "LOW_CONFIDENCE_MAPPING"]); self.assertIn("INTERFACE_DIRECTION_BY_COLUMN_ORDER", r["acknowledged_warnings"])
    def test_invalid_parameters_rejected(self):
        p = load_portfolio(DATA)
        for kw in ({"max_per_wave": 0}, {"wave_weeks": 0}, {"hypercare_weeks": -1}):
            with self.assertRaises(ValueError): analyse(p, **kw)

class Engine(unittest.TestCase):
    def test_capacity_verifier(self):
        import networkx as nx
        G = nx.DiGraph(); G.add_nodes_from("abcd")
        self.assertEqual(check_constraints(G, {"a": 1, "b": 1, "c": 1, "d": 2}, None, 2)[0]["type"], "CAPACITY")
        G2 = nx.DiGraph([("a", "b"), ("b", "c"), ("c", "a")])                    # one indivisible SCC bigger than the cap is allowed
        r = sequence(G2, 2); self.assertEqual(check_constraints(G2, r["wave_of"], r["comp_of"], 2), [])
    def test_unscheduled_asset_reported(self):
        import networkx as nx
        G = nx.DiGraph([("a", "b")]); self.assertEqual([v["type"] for v in check_constraints(G, {"a": 2}, None)], ["UNSCHEDULED"])
    def test_notice_window_rule(self):
        p = load_portfolio(DATA); r = analyse(p, start=dt.date(2027, 1, 11), as_of=dt.date(2026, 12, 6))
        cats = {x["category"] for x in r["risks"]}; self.assertIn("Contract notice window", cats)
        r2 = analyse(p, start=dt.date(2030, 1, 7), as_of=dt.date(2026, 12, 6)); self.assertNotIn("Contract notice window", {x["category"] for x in r2["risks"]})
    def test_start_default_is_a_monday_and_flagged(self):
        r = analyse(load_portfolio(DATA), as_of=dt.date(2026, 12, 6)); self.assertTrue(r["params"]["start_defaulted"]); self.assertEqual(dt.date.fromisoformat(r["params"]["start"]).weekday(), 0)
    def test_ingest_scales_roughly_linearly(self):
        def gen(n):
            rnd = random.Random(7); d = pathlib.Path(tempfile.mkdtemp())
            with open(d / "infrastructure.csv", "w", newline="") as f:
                w = csv.writer(f); w.writerow(["infra_id", "name", "type", "scope", "depends_on"]); [w.writerow([f"I{i}", f"i{i}", "compute", "shared", ""]) for i in range(20)]
            with open(d / "applications.csv", "w", newline="") as f:
                w = csv.writer(f); w.writerow(["app_id", "name", "domain", "scope", "criticality", "hosting", "eol_year"])
                for i in range(n): w.writerow([f"A{i}", f"App {i}", "d", rnd.choice(["carve", "retain"]), rnd.randint(1, 5), f"I{rnd.randrange(20)}", ""])
            with open(d / "interfaces.csv", "w", newline="") as f:
                w = csv.writer(f); w.writerow(["interface_id", "provider", "consumer", "protocol"]); [w.writerow([f"F{i}", f"A{rnd.randrange(n)}", f"A{rnd.randrange(n)}", "x"]) for i in range(n * 2)]
            return d
        t = {}
        for n in (1000, 4000):
            d = gen(n); t0 = time.perf_counter(); load_portfolio(d); t[n] = time.perf_counter() - t0
        self.assertLess(t[4000] / max(t[1000], 1e-3), 9, t)       # linear scaling; quadratic would give ~16x

class Reports(unittest.TestCase):
    def test_pipe_and_newline_escaped_in_tables(self):
        row = md_table(["a"], [["x|y\nz"]]).splitlines()[-1]; self.assertEqual(row, "| x\\|y z |")
    def test_csv_formula_injection_neutralised(self):
        self.assertEqual(csv_safe("=HYPERLINK(1)"), "'=HYPERLINK(1)"); self.assertEqual(csv_safe("ok"), "ok")
    def test_mermaid_ids_safe_with_awkward_asset_ids(self):
        d = mk({"applications.csv": APPS + 'SAP-1,"Say ""hi""",carve,3\nB 2,b,carve,3\n', "interfaces.csv": "interface_id,provider,consumer\nF,SAP-1,B 2\n"})
        out = pathlib.Path(tempfile.mkdtemp()); write_all(analyse(load_portfolio(d), acknowledge="all", start=dt.date(2027, 1, 11)), out)
        mer = (out / "separation_plan.md").read_text().split("```mermaid")[1].split("```")[0]
        self.assertNotIn("SAP-1 -->", mer); self.assertNotIn('"hi"', mer); self.assertIn("N", mer)
    def test_demo_data_is_stamped_and_no_fictional_company_hardcoded(self):
        out = pathlib.Path(tempfile.mkdtemp()); write_all(analyse(load_portfolio(DATA), start=dt.date(2027, 1, 11)), out)
        for n in ("separation_plan.md", "cutover_runbook_draft.md", "risk_register.md", "tsa_exit_schedule.md"):
            self.assertIn("DATA PROVENANCE: DEMO", (out / n).read_text(encoding="utf-8"), n)
        self.assertNotIn("Aurelia", (out / "separation_plan.md").read_text()); self.assertEqual(json.loads((out / "run_manifest.json").read_text())["provenance"]["source"], "demo")
    def test_real_provenance_has_no_banner(self):
        d = pathlib.Path(tempfile.mkdtemp()); shutil.copytree(DATA, d / "p"); (d / "p/provenance.yaml").write_text("source: real\ntitle: Client X carve-out\n")
        out = d / "o"; write_all(analyse(load_portfolio(d / "p"), start=dt.date(2027, 1, 11)), out)
        txt = (out / "separation_plan.md").read_text(encoding="utf-8"); self.assertNotIn("PROVENANCE", txt); self.assertIn("Client X carve-out", txt)
    def test_templates_ship_in_package_and_match_skills(self):
        pkg = ROOT / "src/separation_planner/templates"
        for f in (ROOT / "skills").glob("*/templates/*.md"): self.assertEqual((pkg / f.name).read_text(encoding="utf-8"), f.read_text(encoding="utf-8"), f"template drift: {f.name}")
    def test_works_when_installed_outside_the_repo(self):
        tmp = pathlib.Path(tempfile.mkdtemp()); shutil.copytree(ROOT / "src/separation_planner", tmp / "separation_planner", ignore=shutil.ignore_patterns("__pycache__"))
        code = "from separation_planner.reports import tpl; [tpl(k) for k in ('plan','runbook','tsa','risk')]; print('ok')"
        r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=tmp, env={"PYTHONPATH": str(tmp), "PATH": os.environ["PATH"]}); self.assertEqual(r.stdout.strip(), "ok", r.stderr)

class McpHardening(unittest.TestCase):
    def setUp(self): M.S.__init__(); self.tmp = pathlib.Path(tempfile.mkdtemp()); os.environ["SEPARATION_PLANNER_ROOTS"] = os.pathsep.join([str(ROOT), str(self.tmp)])
    def tearDown(self): os.environ.pop("SEPARATION_PLANNER_ROOTS", None)
    def call(self, name, **a): return M.handle({"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": {"name": name, "arguments": a}})["result"]
    def test_malformed_messages_never_crash(self):
        for bad in ([], 5, "x", None, {"id": 1}, {"jsonrpc": "2.0", "id": 1, "method": 7}, {"jsonrpc": "2.0", "id": 1, "method": "tools/call", "params": []}):
            r = M.handle(bad); self.assertTrue(r is None or "error" in (r if isinstance(r, dict) else r[0]), bad)
        b = M.handle([{"jsonrpc": "2.0", "id": 1, "method": "ping"}, {"jsonrpc": "2.0", "method": "notifications/initialized"}]); self.assertEqual(len(b), 1)
    def test_protocol_version_negotiated(self):
        init = lambda v: M.handle({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": v}})["result"]["protocolVersion"]
        self.assertEqual(init("2024-11-05"), "2024-11-05"); self.assertEqual(init("1999-01-01"), M.SUPPORTED_PROTOCOLS[0])
    def test_missing_required_argument_is_clear(self):
        r = self.call("import_portfolio"); self.assertTrue(r["isError"]); self.assertIn("missing required", r["content"][0]["text"])
    def test_path_sandbox(self):
        self.assertFalse(self.call("import_portfolio", path=str(DATA))["isError"])
        os.environ["SEPARATION_PLANNER_ROOTS"] = str(self.tmp)                      # DATA was loaded; now narrow the sandbox
        for tool, args in (("import_portfolio", {"path": "/etc"}), ("generate_deliverables", {"out_dir": "/etc/x"}),
                           ("evaluate_against_reference", {"reference_path": "/etc/passwd"}), ("export_cypher", {"path": "/etc/x.cypher"})):
            r = self.call(tool, **args); self.assertTrue(r["isError"], tool); self.assertIn("outside the allowed roots", r["content"][0]["text"], tool)
        self.assertTrue(self.call("import_portfolio", path=str(self.tmp / ".." / "etc"))["isError"])             # traversal is resolved before checking
    def test_failed_import_keeps_previous_session(self):
        self.assertFalse(self.call("import_portfolio", path=str(DATA))["isError"]); bad = self.tmp / "bad"; bad.mkdir(); (bad / "applications.csv").write_text("")
        self.assertTrue(self.call("import_portfolio", path=str(bad))["isError"]); self.assertEqual(M.S.path, DATA.resolve()); self.assertFalse(self.call("check_constraints")["isError"])
    def test_acknowledge_flow_and_validation_detail(self):
        d = mk({"applications.csv": APPS + "A1,x,carve,3\nA2,y,carve,3\n", "interfaces.csv": "id;col_a;col_b\nF1;A1;A2\n"}); self.tmp = d.parent; os.environ["SEPARATION_PLANNER_ROOTS"] = str(d.parent)
        self.call("import_portfolio", path=str(d)); r = self.call("compute_waves"); self.assertTrue(r["isError"]); self.assertIn("INTERFACE_DIRECTION_BY_COLUMN_ORDER", r["content"][0]["text"])
        self.assertTrue(self.call("acknowledge_warnings", codes=["BOGUS"])["isError"])
        self.assertFalse(self.call("acknowledge_warnings", codes=["INTERFACE_DIRECTION_BY_COLUMN_ORDER", "LOW_CONFIDENCE_MAPPING"])["isError"]); self.assertFalse(self.call("compute_waves")["isError"])
    def test_wave_params_are_merged_not_reset(self):
        self.call("import_portfolio", path=str(DATA)); self.call("compute_waves", start="2027-03-01", wave_weeks=8); r = json.loads(self.call("compute_waves", max_assets_per_wave=6)["content"][0]["text"])
        self.assertEqual((r["params"]["start"], r["params"]["wave_weeks"], r["params"]["max_per_wave"]), ("2027-03-01", 8, 6))

class Neo4jPayload(unittest.TestCase):
    def test_payload_matches_graph(self):
        p = load_portfolio(DATA); res = analyse(p); pl = graph_payload(p, res["G"], res["seq"]["wave_of"])
        self.assertEqual(sum(map(len, pl["nodes"].values())), res["G"].number_of_nodes()); self.assertEqual(len(pl["edges"]), res["G"].number_of_edges())
        self.assertTrue(all("wave" in n for ns in pl["nodes"].values() for n in ns if n["id"] in res["seq"]["wave_of"]))
    def test_hostile_strings_cannot_break_exported_statements(self):
        s = q("a';\nMATCH (n) DETACH DELETE n //"); self.assertNotIn("\n", s); self.assertTrue(s.startswith("'") and s.endswith("'"))

class Cli(unittest.TestCase):
    def run_cli(self, *a): return subprocess.run([sys.executable, "-m", "separation_planner.cli", *a], capture_output=True, text=True, cwd=ROOT, env={"PYTHONPATH": str(ROOT / "src"), "PATH": os.environ["PATH"]})
    def test_exit_codes(self):
        out = tempfile.mkdtemp(); self.assertEqual(self.run_cli("run", "--data", "data/portfolio", "--out", out, "--start", "2027-01-11").returncode, 0)
        self.assertEqual(self.run_cli("run", "--data", str(mk({"applications.csv": ""})), "--out", out).returncode, 2)
        bad = mk({"applications.csv": APPS + ",g,carve,3\n"}); r = self.run_cli("run", "--data", str(bad), "--out", out); self.assertEqual(r.returncode, 1); self.assertIn("NOT READY", r.stderr)
    def test_evaluate_command_exists(self):
        r = self.run_cli("evaluate", "--data", "data/portfolio", "--reference", "data/reference/expert_plan.yaml"); self.assertEqual(r.returncode, 0, r.stderr); self.assertIn("Kendall", r.stdout)

if __name__ == "__main__": unittest.main()
