"""Rebuild the three examples from their snapshots and check what USAGE.md says about them.

Run: python3 -m unittest discover -s tests      (offline; no API calls)
"""
import json, os, shutil, subprocess, sys, tempfile, unittest
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from repomapper.build import build  # noqa: E402

SITE = os.path.join(ROOT, "examples", "site.json")


def read(*parts):
    with open(os.path.join(*parts)) as f:
        return f.read()


class Examples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.out = tempfile.mkdtemp(prefix="repomapper-test-")
        build(SITE, out=cls.out, log=lambda *a: None)
        cls.data = {o: json.loads(read(cls.out, "data", f"{o}.json"))
                    for o in ("bankonme", "interplanetaryfilesystem", "PYTHAI")}

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.out)

    def test_files(self):
        for f in ("index.html", "bankonme.html", "interplanetaryfilesystem.html", "styled.css", "app.js",
                  "dapp.mjs", "server.js", "bankon.xml", "llms.txt", "data/bankonme.js",
                  "bankonme/REPOMAP.md", "bankonme/bankonme-repomap.csv",
                  "interplanetaryfilesystem/REPOMAP.md", "PYTHAI.html", "PYTHAI/REPOMAP.md",
                  "gfx/repomapper-logo.svg"):
            self.assertTrue(os.path.isfile(os.path.join(self.out, f)), f)

    def test_bankonme(self):
        rs = self.data["bankonme"]
        self.assertEqual(len(rs), 452)
        self.assertEqual(sum(r["o"] for r in rs), 23)
        self.assertEqual(sum(1 for r in rs if not r["o"] and not r["u"] and not r.get("b")), 14)
        self.assertEqual(sum(1 for r in rs if r.get("v")), 44)
        self.assertEqual([(r["n"], r["b"]) for r in rs if r.get("b")], [("cgminer-binaries", "2016-03-07")])
        self.assertEqual(min(rs, key=lambda r: r["ts"])["n"], "bitcoinz")
        self.assertEqual(max(rs, key=lambda r: r["ts"])["n"], "quorum")

    def test_interplanetaryfilesystem(self):
        rs = self.data["interplanetaryfilesystem"]
        self.assertEqual(len(rs), 77)
        self.assertEqual(sorted(r["n"] for r in rs if r["o"]), [".github", "lightspeed"])
        self.assertNotIn("gw", {r["n"] for r in rs}, "a private repository leaked into the map")
        self.assertNotIn("Other", {r["c"] for r in rs}, "a repository fell through to the default category")

    def test_pythai_on_hugging_face(self):
        rs = self.data["PYTHAI"]
        self.assertEqual([sum(r["t"] == t for r in rs) for t in ("model", "dataset", "space")], [25, 8, 7])
        self.assertEqual(sum(1 for r in rs if not r["o"]), 20)
        self.assertNotIn("Other", {r["c"] for r in rs}, "a repository fell through to the default category")
        granite = next(r for r in rs if r["n"] == "granite-4.2-3b-fork")
        self.assertEqual((granite["u"], granite["bm"]), ("ibm-granite/granite-4.2-3b", ["ibm-granite/granite-4.1-3b-base"]))
        text = read(self.out, "PYTHAI", "REPOMAP.md") + read(self.out, "bankon.xml")
        self.assertIn("https://huggingface.co/spaces/PYTHAI/savante", text)
        self.assertNotIn("github.com/PYTHAI", text)

    def test_theme_and_lead(self):
        tmp = tempfile.mkdtemp(prefix="repomapper-theme-")
        try:
            os.mkdir(os.path.join(tmp, "o"))
            for name, text in (("my.css", "a{}"), ("hub.html", "<p>hub lead</p>"), ("o/org.html", "<p>org lead</p>"),
                               ("o/c.json", json.dumps({"org": "interplanetaryfilesystem", "lead": "org.html"})),
                               ("site.json", json.dumps({"snapshots": os.path.join(ROOT, "examples", "snapshots"),
                                                         "theme": "my.css", "lead": "hub.html", "orgs": ["o/c.json"]}))):
                with open(os.path.join(tmp, name), "w") as f:
                    f.write(text)
            out = build(os.path.join(tmp, "site.json"), log=lambda *a: None)
            self.assertEqual(read(out, "theme.css"), "a{}")
            for page, text in (("index.html", "hub lead"), ("interplanetaryfilesystem.html", "org lead")):
                self.assertIn(text, read(out, page))
                self.assertIn('href="theme.css"', read(out, page))
        finally:
            shutil.rmtree(tmp)
        self.assertNotIn("theme.css", read(self.out, "index.html"))

    def test_board(self):
        tmp = tempfile.mkdtemp(prefix="repomapper-board-")
        try:
            for name, obj in (("c.json", {"org": "interplanetaryfilesystem", "layout": "board", "categories": [
                                  {"name": "IPFS", "pattern": "ipfs", "group": "Storage"},
                                  {"name": "Tokens", "pattern": "nft", "group": "Storage"}]}),
                              ("site.json", {"snapshots": os.path.join(ROOT, "examples", "snapshots"), "orgs": ["c.json"]})):
                with open(os.path.join(tmp, name), "w") as f:
                    json.dump(obj, f)
            out = build(os.path.join(tmp, "site.json"), log=lambda *a: None)
            self.assertIn('id="board"', read(out, "interplanetaryfilesystem.html"))
            self.assertIn('"groups": [{"name": "Storage", "categories": ["IPFS", "Tokens"]}, {"name": "More"',
                          read(out, "data", "interplanetaryfilesystem.js"))
            self.assertTrue(os.path.isfile(os.path.join(out, "board.js")))
        finally:
            shutil.rmtree(tmp)
        self.assertFalse(os.path.exists(os.path.join(self.out, "board.js")))

    def test_xml_and_llms(self):
        root = ET.parse(os.path.join(self.out, "bankon.xml")).getroot()
        self.assertEqual(root.tag, "bankon")
        self.assertEqual([o.get("repositories") for o in root.findall("organization")], ["452", "77", "40"])
        llms = read(self.out, "llms.txt")
        self.assertTrue(llms.startswith("# bankon repository maps\n"))
        self.assertIn("First repository: bitcoinz, 2014-04-15 16:55:44 UTC", llms)

    def test_dapp_module(self):
        dapp = read(self.out, "dapp.mjs")
        self.assertNotIn("/*@", dapp, "a template placeholder was left in dapp.mjs")
        if shutil.which("node"):
            js = (f"import {{loadAll, stats}} from '{os.path.join(self.out, 'dapp.mjs')}';"
                  "const a = await loadAll();"
                  "console.log(JSON.stringify(Object.fromEntries(Object.entries(a).map(([o, m]) => [o, stats(m.repos).repositories]))));")
            res = subprocess.run(["node", "--input-type=module", "-e", js], capture_output=True, text=True, check=True)
            self.assertEqual(json.loads(res.stdout), {"bankonme": 452, "interplanetaryfilesystem": 77, "PYTHAI": 40})


if __name__ == "__main__":
    unittest.main()
