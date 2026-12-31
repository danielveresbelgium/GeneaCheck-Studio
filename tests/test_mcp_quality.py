"""Synthetic privacy and interpretation regressions for the 1.0.2 MCP scans."""

from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from app.api import Core, ALL
from app.agent import AgentService
from app.audit import AUDITS
from test_mcp import Client


class Quality(unittest.TestCase):
    def make(self, records, living=False, *, mode="strict"):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "test.gcs"
        ged = self.path.with_suffix(".ged")
        ged.write_text("0 HEAD\n1 GEDC\n2 VERS 7.0\n" + records + "0 TRLR\n")
        with Core(self.path, ALL, gedcom=ged):
            pass
        self.service = AgentService(self.path, living=living, reports=True, mode=mode)

    def scan(self, name, **args):
        return self.service.call("project_" + name, dict(limit=50, **args))["data"]

    def test_calendar_threshold(self):
        self.make(
            "".join(
                f"0 @X{i}@ INDI\n1 DEAT Y\n1 BIRT\n2 DATE {b}\n1 {kind}\n2 DATE {d}\n"
                for i, (b, kind, d) in enumerate(
                    [
                        ("1731", "CHR", "29 JUN 1736"),
                        ("1759", "CHR", "20 MAY 1768"),
                        ("1 MAR 1799", "BAPM", "1 MAR 1800"),
                        ("1800", "BAPM", "1 JAN 1802"),
                        ("ABT 1800", "CHR", "1803"),
                        ("BET 1800 AND 1802", "CHR", "1803"),
                    ]
                )
            )
        )
        r = self.scan("date_conflicts", code="late_baptism", detail=True)
        self.assertEqual([x["ids"][0] for x in r["items"]], ["@X0@", "@X1@", "@X3@"])
        self.assertEqual(r["by_severity"], {"warning": 3})
        self.assertEqual(r["items"][0]["minimum_days"], 1642)
        for years, count in [(5, 1), (10, 0)]:
            self.assertEqual(
                self.scan("date_conflicts", code="late_baptism", baptism_years=years)[
                    "total"
                ],
                count,
            )

    def include_weak_namesakes(self):
        # Check the new default first, then exercise the original relationship
        # and redaction assertions with an explicitly permissive project.
        from app.i18n import legacy
        self.assertEqual(self.scan("possible_duplicates")["total"], 0)
        with Core(self.path, ALL) as core:
            p = core._p
            p.change("Settings", settings=p.settings | {
                "threshold": 10, "weights": {
                    legacy("matching.name_variant"): 50,
                    legacy("matching.lifespan_conflict"): 0,
                }
            })

    def test_visible_ancestry(self):
        self.make(
            "0 @A@ INDI\n1 NAME Jan /Aal/\n1 DEAT\n2 DATE 1584\n0 @B@ INDI\n1 BURI\n2 PLAC Town\n0 @C@ INDI\n1 NAME Johannes /Aal/\n1 BIRT\n2 DATE 1575\n1 DEAT\n2 DATE 1636\n0 @H@ INDI\n1 NAME Secret /Aal/\n1 BIRT\n2 DATE 1450\n0 @L@ INDI\n1 DEAT N\n0 @F@ FAM\n1 HUSB @A@\n1 WIFE @H@\n1 CHIL @B@\n0 @G@ FAM\n1 HUSB @B@\n1 CHIL @C@\n0 @K@ FAM\n1 HUSB @L@\n",
            mode="strict",  # Birth in 1450 alone must not qualify in strict mode.
        )
        self.include_weak_namesakes()
        for tool in AUDITS:
            r = self.service.call(tool, dict(detail=True))["data"]
            for protected in ("@H@", "@L@", "Secret", "1450"):
                self.assertNotIn(protected, str(r))
            cov = r["coverage"]
            self.assertEqual(
                (cov["people_total"], cov["people"], cov["people_excluded"]), (5, 3, 2)
            )
            self.assertEqual(cov["family_reasons"], dict(mixed=1, no_visible_members=1))
            self.assertEqual(cov["people_reasons"], dict(death_not_confirmed=2))
        d = self.scan("possible_duplicates")["items"][0]
        self.assertEqual(
            d["relationship"],
            dict(type="grandparent", generations=2, path=["@A@", "@B@", "@C@"]),
        )
        self.assertTrue(d["cycle_risk"])
        self.assertEqual(d["comparison"]["DEAT"], "disjoint")
        self.assertEqual(d["comparison"]["lifespan"], "unknown")
        self.assertEqual(
            AgentService(self.path, living=True).call("project_missing_data", {})[
                "data"
            ]["coverage"]["families"],
            3,
        )

    def test_hidden_bridge(self):
        self.make(
            "0 @A@ INDI\n1 NAME Jan /Aal/\n1 DEAT Y\n0 @B@ INDI\n0 @C@ INDI\n1 NAME Jan /Aal/\n1 DEAT Y\n0 @F@ FAM\n1 HUSB @A@\n1 CHIL @B@\n0 @G@ FAM\n1 HUSB @B@\n1 CHIL @C@\n"
        )
        self.include_weak_namesakes()
        r = self.scan("possible_duplicates", detail=True)["items"][0]
        self.assertFalse(r["cycle_risk"])
        self.assertEqual(r["relationship"]["type"], "not_established")
        self.assertNotIn("@B@", str(r))

    def test_distinct_families(self):
        self.make(
            "".join(
                f"0 @A{i}@ INDI\n1 NAME Jo /Post/\n1 BIRT\n2 DATE {birth}\n1 DEAT\n2 DATE {death}\n0 @B{i}@ INDI\n0 @C{i}@ INDI\n0 @F{i}@ FAM\n1 HUSB @A{i}@\n1 WIFE @B{i}@\n1 CHIL @C{i}@\n"
                for i, (birth, death) in enumerate(
                    [("1712", "1764"), ("7 SEP 1712", "24 DEC 1764")]
                )
            ),
            True,
        )
        d = self.scan("possible_duplicates", detail=True)["items"][0]
        self.assertEqual(d["comparison"]["lifespan"], "overlap")
        self.assertEqual(d["comparison"]["families"], "different")
        for ident, f in zip(d["ids"], d["visible_family"]):
            self.assertEqual(
                f,
                dict(
                    partners=[ident.replace("A", "B")],
                    children=[ident.replace("A", "C")],
                ),
            )

    def test_direct_and_disjoint(self):
        self.make(
            "0 @A@ INDI\n1 NAME Jo /Post/\n1 DEAT\n2 DATE 1800\n0 @B@ INDI\n1 NAME Jo /Post/\n1 BIRT\n2 DATE 1810\n0 @F@ FAM\n1 HUSB @A@\n1 CHIL @B@\n",
            True,
        )
        self.include_weak_namesakes()
        d = self.scan("possible_duplicates")["items"][0]
        self.assertEqual(d["relationship"]["type"], "parent")
        self.assertTrue(d["cycle_risk"])
        self.assertEqual(d["comparison"]["lifespan"], "disjoint")

    def test_names_sources(self):
        self.make(
            "0 @A@ INDI\n1 NAME /Post/\n1 SOUR @S@\n1 BIRT\n0 @B@ INDI\n1 NAME Mo\n1 BIRT\n2 SOUR\n2 SOUR @S@\n0 @C@ INDI\n1 NAME //\n1 BIRT\n0 @D@ INDI\n1 NAME\n2 GIVN Eva\n2 SURN Post\n1 SOUR\n2 TEXT Quotation\n0 @S@ SOUR\n1 TITL Book\n",
            True,
        )
        rows = self.scan("missing_data")["items"]
        for code, owner in [
            ("given_name", "@A@"),
            ("surname", "@B@"),
            ("name", "@C@"),
            ("source", "@C@"),
        ]:
            self.assertEqual([r["ids"][0] for r in rows if r["code"] == code], [owner])
        self.assertEqual(
            {
                r["ids"][0]: r["record_has_source"]
                for r in rows
                if r["code"] == "event_SOUR"
            },
            {"@A@": True, "@C@": False},
        )
        a = self.service.call("source_get", dict(id="@S@"))["data"]["availability"]
        self.assertEqual(
            (a["metadata"], a["original"], a["transcription"]),
            ("available", "not_accessed", "absent"),
        )

    def test_protocol_and_descriptions(self):
        self.make("0 @A@ INDI\n1 DEAT Y\n1 BIRT\n2 DATE 1800\n1 CHR\n2 DATE 1804\n")
        c = Client(self.path)
        self.addCleanup(c.close)
        tools = {t["name"]: t for t in c.rpc("tools/list", {})["tools"]}
        for k in AUDITS:
            self.assertIn("coverage", tools[k]["description"])
            self.assertIn("no hits", tools[k]["description"])
            self.assertTrue(tools[k]["annotations"]["readOnlyHint"])
        for bad in (-1, 101, True):
            self.assertFalse(c.tool("project_date_conflicts", baptism_years=bad)["ok"])
        self.assertEqual(c.tool("project_date_conflicts")["data"]["total"], 1)
        self.assertEqual(
            c.tool("project_date_conflicts", baptism_years=4)["data"]["total"], 0
        )
