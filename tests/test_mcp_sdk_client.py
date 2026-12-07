"""Conformance test with the OFFICIAL MCP Python SDK client talking to the server over stdio. Skipped when the `mcp` package is absent (CI installs it)."""
import asyncio, json, os, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[1]
try:
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
except ImportError: ClientSession = None

@unittest.skipIf(ClientSession is None, "mcp SDK not installed")
class SdkClient(unittest.TestCase):
    def test_full_session_through_official_client(self):
        async def go():
            params = StdioServerParameters(command=sys.executable, args=["-m", "separation_planner.mcp_server"],
                env={"PYTHONPATH": str(ROOT / "src"), "PATH": os.environ["PATH"], "SEPARATION_PLANNER_ROOTS": str(ROOT)})
            async with stdio_client(params) as (r, w):
                async with ClientSession(r, w) as s:
                    init = await s.initialize(); tools = {t.name for t in (await s.list_tools()).tools}
                    self.assertIn("compute_waves", tools); self.assertIn("resolve_enum_labels_with_llm", tools); self.assertIn("acknowledge_warnings", tools)
                    ok = await s.call_tool("import_portfolio", {"path": str(ROOT / "data/portfolio")}); self.assertFalse(ok.isError)
                    waves = await s.call_tool("compute_waves", {"start": "2027-01-11"}); self.assertFalse(waves.isError)
                    self.assertGreater(len(json.loads(waves.content[0].text)["waves"]), 3)
                    chk = await s.call_tool("check_constraints", {}); self.assertTrue(json.loads(chk.content[0].text)["ok"])
                    bad = await s.call_tool("import_portfolio", {"path": "/etc"}); self.assertTrue(bad.isError)
        asyncio.run(go())

if __name__ == "__main__": unittest.main()
