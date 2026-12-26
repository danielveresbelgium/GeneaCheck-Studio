from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from app.api import Core, ALL
from app.agent import AgentService
from app.audit import AUDITS
from test_mcp import Client, fixture


class Patch102(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.path = Path(d.name) / "demo.gcs"

    def make(self, text):
        g = self.path.with_suffix(".ged")
        g.write_text("0 HEAD\n1 GEDC\n2 VERS 7.0\n" + text + "0 TRLR\n")
        with Core(self.path, ALL, gedcom=g):
            pass
        return AgentService(self.path, living=True, reports=True)

    def test_roundtrip(self):
        self.make(
            "0 @P@ INDI\n1 NAME Jo /Post/\n0 @C@ INDI\n1 NOTE archived @P@ entry\n"
        )
        with Core(self.path, ALL) as c:
            p = c._p
            old = p.s
            c.apply(c.approve(c.prepare("delete", id="@P@"), resolve=True))
            new = p.s
            self.assertNotIn("0 @P@", new)
            self.assertIn("archived @P@", new)
            for step, text in [(-1, old), (1, new)]:
                p.change(step=step)
                self.assertEqual(p.s, text)
                self.assertTrue(c.integrity())
            c.save()
        with Core(self.path, ALL) as c:
            self.assertTrue(c.integrity())
            self.assertEqual(c._p.s, new)
            out = self.path.with_name("export.ged")
            c._p.export(out)
            self.assertEqual(out.read_bytes().decode("utf-8-sig"), new)

    def test_pointers(self):
        self.make(
            "0 @P@ INDI\n1 FAMS @F@\n0 @F@ FAM\n1 HUSB @P@\n1 CHIL @C@\n0 @C@ INDI\n0 @X@ INDI\n1 FAMC @OLD@\n0 @A@ INDI\n1 ASSO @Z@\n0 @Z@ INDI\n"
        )
        with Core(self.path, ALL) as c:
            for x, reason in [
                ("@P@", "reciprocal"),
                ("@C@", "missing FAMC"),
                ("@X@", "@OLD@"),
                ("@Z@", "ASSO"),
                ("@none@", "ambiguous"),
            ]:
                with self.assertRaisesRegex(ValueError, reason):
                    c.prepare("delete", id=x)
            self.assertTrue(c.integrity())

    def test_dates(self):
        a = self.make(
            "".join(
                f"0 @I{i}@ INDI\n1 BIRT\n2 DATE {v}\n1 DEAT\n2 DATE 1800\n"
                for i, v in enumerate(
                    [
                        "1900",
                        "ABT 1900",
                        "BEF 1900",
                        "AFT 1900",
                        "BET 1900 AND 1910",
                        "FROM 1900 TO 1910",
                        "JAN 1900",
                    ]
                )
            )
            + "0 @T@ INDI\n1 BIRT\n2 DATE 1800\n2 DATE 1900\n1 BAPM\n2 DATE 1799\n1 CHR\n2 DATE 1930\n1 DEAT\n2 DATE 1950\n"
        )
        r = a.call("project_date_conflicts", dict(limit=50))["data"]
        self.assertEqual(r["by_code"]["DEAT_before_BIRT"], 6)
        for k in [
            "late_baptism",
            "high_age",
            "conflicting_dates",
            "BAPM_before_BIRT",
            "uncertain_order",
        ]:
            self.assertIn(k, r["by_code"])
        self.assertEqual(
            a.call(
                "project_date_conflicts",
                dict(severity="error", code="DEAT_before_BIRT"),
            )["data"]["total"],
            2,
        )

    def test_cycles(self):
        a = self.make(
            "0 @A@ INDI\n1 NAME Jan /Vink/\n1 BIRT\n2 DATE 1880\n0 @B@ INDI\n1 NAME Johannes /Vinck/\n1 BIRT\n2 DATE MAR 1880\n0 @F@ FAM\n1 HUSB @A@\n1 CHIL @B@\n1 CHIL @X@\n0 @G@ FAM\n1 HUSB @B@\n1 CHIL @A@\n"
        )
        r = a.call("project_possible_duplicates", {})["data"]["items"][0]
        self.assertTrue(r["cycle_risk"])
        self.assertEqual(r["comparison"]["BIRT"], "overlap")
        codes = a.call("project_relationship_audit", {})["data"]["by_code"]
        for k in ["invalid_member", "missing_FAMS", "cycle", "parent_age"]:
            self.assertIn(k, codes)

    def test_protocol(self):
        fixture(self.path)
        c = Client(self.path, "--reports")
        self.addCleanup(c.close)
        for name in AUDITS:
            r = c.tool(name, limit=1, detail=True)["data"]
            self.assertNotIn("@B@", str(r))
            self.assertNotIn("Ada", str(r))
            self.assertEqual(r["coverage"]["people"], 2)
            self.assertFalse(c.tool(name, limit=51)["ok"])
            if name == "project_missing_data":
                self.assertTrue(r["truncated"])
                self.assertEqual(r["next_offset"], 1)
                self.assertNotEqual(
                    c.tool(name, offset=1, limit=1)["data"]["items"], r["items"]
                )
        self.assertEqual(
            c.tool("source_get", id="@S@", detail=True)["data"]["transcription"], []
        )

    def test_source(self):
        a = self.make(
            "0 @P@ INDI\n1 DEAT Y\n1 SOUR @S@\n2 PAGE 10\n0 @S@ SOUR\n1 TITL Book\n1 TEXT Text\n1 REPO @R@\n2 CALN 123\n1 WWW https://example.org\n"
        )
        data = a.call("source_get", dict(id="@S@", detail=True))["data"]
        self.assertEqual(data["transcription"], ["Text"])
        self.assertEqual(data["items"][0]["PAGE"], ["10"])
        self.assertEqual(data["metadata"]["CALN"], ["123"])
        self.assertEqual(data["availability"]["original"], "not_accessed")
        self.assertNotIn(
            "123",
            str(
                AgentService(self.path, reports=True).call(
                    "source_get", dict(id="@S@", detail=True)
                )["data"]
            ),
        )
