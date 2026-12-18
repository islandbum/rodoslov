import unittest
from pathlib import Path
import sys
import json

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

class Connector(unittest.IsolatedAsyncioTestCase):
    async def test_live(self):
        path = Path(__file__).resolve().parents[1]
        params = StdioServerParameters(command=sys.executable, args=[str(path / "connector.py")])
        async with stdio_client(params) as (r, w), ClientSession(r, w) as client:
            await client.initialize()
            tools = await client.list_tools()
            self.assertEqual({t.name for t in tools.tools}, {"start_family", "archive_plan", "guide", "reading_check", "age_to_birth"})
            response = await client.get_prompt("rodoslov", arguments={"language":"kk"})
            self.assertIn("Сәлем", response.messages[0].content.text)
            for lang in "ru uk be kk ky uz tg tk az hy ka ro en".split():
                result = await client.call_tool("start_family", {"language":lang})
                self.assertIn("@islandbum", result.content[0].text)
            result = await client.call_tool("archive_plan", {"place":"თბილისში", "year":1905})
            self.assertIn("archive.gov.ge", result.content[0].text)
            data = json.loads((path/"examples/demo.json").read_text(encoding="utf8"))
            check = await client.call_tool("reading_check", {"volume":data["volumes"][0]})
            self.assertFalse(check.isError)
            self.assertIn("Анны", check.content[0].text)
            response = await client.call_tool("age_to_birth", {"at":"1901-03-20","age":7,"unit":"months"})
            self.assertIn("1900-07-21", response.content[0].text)
            v = data["volumes"][0]
            v["read"][1]["legible"] = "false"
            bad = await client.call_tool("reading_check", {"volume": v})
            self.assertIn("legible", bad.content[0].text)
            for section in ("tools", "field", "archives", "skill"):
                self.assertFalse((await client.call_tool("guide", {"section":section})).isError)
            self.assertTrue((await client.call_tool("guide", {"section":"../outside"})).isError)
