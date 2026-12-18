import json
from copy import deepcopy
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from engine.case import audit, create, handoff, compare
from engine.reading import inspect_volume, birth_window
from engine.routes import directory, plan, ROOT
from engine.voices import LANGS, welcome, captions


class Workflow(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((ROOT/"examples/demo.json").read_text(encoding="utf8"))
        self.v = self.data["volumes"][0]
        self.goal = self.v["results"]["Рождение Анны"]

    def test_briefs(self):
        places = ["Москва", "у Києві", "ў Гродне", "Алматыда", "Бишкекте", "Toshkentda",
                  "Тоҷикистон", "Aşgabatda", "Bakıda", "Երևանում", "თბილისში", "Chișinău", "Tbilisi"]
        self.assertEqual(len(places), len(LANGS))
        for lang, place in zip(LANGS, places):
            with self.subTest(lang=lang):
                self.assertEqual(len(captions(lang)), 18)
                text = welcome(lang)
                self.assertTrue(text.startswith("> "))
                self.assertIn("@islandbum", text)
                self.assertIn("4. ", text)
                self.assertTrue(plan(place)["candidates"])
                self.assertIn(text, (ROOT/f"README.{lang}.md").read_text(encoding="utf8"))

    def test_routes(self):
        self.assertIn("Гродно", plan("Гродна, Беларусь", 1898)["candidates"][0]["archive"])
        self.assertEqual(plan("Тифлис")["candidates"], plan("თბილისი")["candidates"])
        self.assertTrue(plan("Россия", 1916, "military")["candidates"][0]["url"].startswith("https://gwar"))
        self.assertIn("pamyat", plan("СССР", 1943, "military")["candidates"][0]["url"])
        self.assertIn("дело 23", plan("Москва", basis="дело 23")["first"])
        self.assertIn("приход", plan("Казань", 1875)["look_for"])
        self.assertIn("акт", plan("Казань", 1975)["look_for"])
        self.assertTrue(plan("Александровка")["clarify"])
        self.assertFalse(plan("Александровка")["candidates"])
        self.assertTrue(plan("Пенза или Томск")["clarify"])
        for row in directory():
            self.assertTrue(row["url"].startswith("https://"))
            self.assertNotIn(None, row)

    def test_source_lineage(self):
        self.assertEqual([r["sources"] for r in audit(self.data)["links"]], [2, 1, 0])
        self.data["links"][0]["against"].append("B")
        self.assertEqual(audit(self.data)["links"][0]["state"], "спор")
        self.data["links"][0]["for"].append("missing")
        self.assertTrue(audit(self.data)["issues"])

    def test_compare(self):
        after = deepcopy(self.data)
        del after["people"]["p4"]
        after["documents"]["A"]["excerpt"] = "new reading"
        after["volumes"][0]["results"]["Рождение Веры"]["outcome"] = "open"
        changes = compare(self.data, after)
        self.assertEqual(compare(self.data, self.data), [])
        self.assertIn({"kind":"человек","item":"p4","change":"убрано"}, changes)
        self.assertEqual(sum(r["kind"] == "сверить родство" for r in changes), 2)
        self.assertTrue(any(r["kind"] == "находка" and r["change"] == "убрано" for r in changes))

    def test_cycle(self):
        self.data["links"][2]["parent"] = "p1"
        self.assertTrue(audit(self.data)["issues"])

    def test_unread_and_false_string(self):
        self.v["read"][1]["legible"] = "false"
        self.assertTrue(inspect_volume(self.v)[0])
        self.v["read"][1]["legible"] = False
        self.assertTrue(inspect_volume(self.v)[0])
        self.v["mode"] = "skim"
        self.goal["outcome"] = "open"
        self.assertFalse(inspect_volume(self.v)[0])
        for key in ("ref","reader"):
            self.v[key] = " "
            self.assertTrue(inspect_volume(self.v)[0])
            self.v[key] = "x"

    def test_scope(self):
        self.assertFalse(inspect_volume(self.v)[0])
        for key in ("role","event","column","period","side","complete"):
            zone = self.v["read"][0]["areas"][0]
            old = zone[key]
            zone[key] = "wrong"
            self.assertTrue(inspect_volume(self.v)[0])
            zone[key] = old
        self.v["read"].pop()
        self.assertTrue(inspect_volume(self.v)[0])
        self.v["scope"]["Рождение Анны"]["frames"] = [8,8]
        self.assertFalse(inspect_volume(self.v)[0])
        self.v["mode"] = "skim"
        self.assertTrue(inspect_volume(self.v)[0])

    def test_time_checks(self):
        row = self.v["read"][0]
        for k, bad in (("year", 1911), ("year_note", ""), ("month_note", " ")):
            old, row[k] = row[k], bad
            self.assertTrue(inspect_volume(self.v)[0])
            row[k] = old
        self.v["targets"].append("X")
        self.assertTrue(inspect_volume(self.v)[0])

    def test_review_tied_to_material(self):
        self.assertNotIn("miss", handoff(self.data))
        version = audit(self.data)["reread"][0]["version"]
        self.goal["review"] = dict(version=version, reader="reader-1", note="checked", verdict="agree")
        self.assertTrue(audit(self.data)["reread"])
        self.goal["review"]["reader"] = "reader-2"
        self.assertFalse(audit(self.data)["reread"])
        self.goal["review"]["verdict"] = "disagree"
        self.assertTrue(audit(self.data)["issues"])
        self.v["material"] = "new-set"
        self.assertTrue(audit(self.data)["reread"])

    def test_birth(self):
        self.assertEqual(birth_window("1901-03-20", 7, "months")["from"], "1900-07-21")
        self.assertEqual(birth_window("2000-02-29", 1)["through"], "1999-02-28")
        with self.assertRaises(ValueError):
            birth_window("1900-01-01",-1)

    def test_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = create(Path(tmp)/"test")
            for flag, expected in (("false",1),(True,0)):
                self.v["read"][1]["legible"] = flag
                path.write_text(json.dumps(self.data))
                proc = subprocess.run([sys.executable, str(ROOT/"rodoslov.py"), "audit", str(path)],
                                      capture_output=True)
                self.assertEqual(proc.returncode, expected, proc.stderr)
            with self.assertRaises(FileExistsError):
                create(path.parent)
            with self.assertRaises(ValueError):
                create(ROOT/"test-case")

    def test_spread(self):
        from PIL import Image
        from engine.strips import strips
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp)/"page.png"
            Image.new("RGB",(500,1200),"white").save(source)
            original = source.read_bytes()
            result = strips(source, Path(tmp)/"parts",500,100)
            self.assertEqual([r["y_start"] for r in result["regions"]],[0,400,800])
            self.assertEqual(result["regions"][-1]["y_stop_exclusive"],1200)
            self.assertEqual(original,source.read_bytes())
            with self.assertRaises(ValueError):
                strips(source,Path(tmp)/"bad",500,500)

    def test_pdf(self):
        from engine.edition import label, publish
        self.assertNotIn("hidden",label({"name":"hidden"}))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"edition"
            publish(self.data, ROOT/"examples", path, "p1")
            for pdf in ("book.pdf","tree-A1.pdf"):
                self.assertTrue((path/pdf).read_bytes().startswith(b"%PDF-"))
