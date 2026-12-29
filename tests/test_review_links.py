"""Regression for #4. Disposable projects only."""
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from app.project import Project
from app.record_edit import deletion
from app.expansion import detach
from app.tree import Tree

GED = """0 HEAD
1 GEDC
2 VERS 7.0
0 @F1@ FAM
1 HUSB @P@
0 @P@ INDI
1 NAME Parent /Test/
1 FAMS @F1@
0 @X@ INDI
1 NAME Other /Test/
0 @U@ INDI
1 NAME Unrelated /Test/
1 BIRT
2 DATE UNKNOWN_A
1 DEAT
2 DATE UNKNOWN_B
1 SOUR @S@
0 @S@ SOUR
1 TITL Synthetic
0 TRLR
"""


class ReviewLinks(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        ged = self.root / "example.ged"
        ged.write_text(GED, encoding="utf8", newline="")
        self.p = Project(ged.with_suffix(".gcs"), ged)
        self.addCleanup(lambda: self.p.db.close())
        self.p._synchronous = True
        self.meta = {"_discoveries": [{"target": "@U@", "status": "Pending", "id": "test1"}],
                     "_project": {"name": "Synthetic"},
                     "_research": {"schema": 1, "tasks": {"a": {"target": "@U@"}},
                                   "evidence": {"b": {"target": "@U@"}}, "documents": {}}}
        marks = dict(self.meta)
        for detail, key in self.findings():
            marks[key] = 1 if detail.endswith("A") else 2
            marks["note:" + key] = "review " + detail
            marks["pair:" + key] = "deferred"
        self.p.change("review", marks=marks)

    def findings(self):
        return [(d, k) for _, i, _, d, k in self.p.results
                if self.p.rs[i][0].id == "@U@" and "UNKNOWN_" in d]

    def verify(self, name):
        self.assertEqual(len(self.findings()), 2)
        out = self.root / (name + ".json")
        self.p.export(out)
        rows = json.loads(out.read_text(encoding="utf8"))["findings"]
        for detail, key in self.findings():
            self.assertEqual(self.p.marks.get("note:" + key), "review " + detail)
            self.assertEqual(self.p.marks[key], 1 if detail.endswith("A") else 2)
            self.assertEqual(self.p.marks["pair:" + key], "deferred")
            self.assertTrue(any(detail in r.values() and "review " + detail in r.values() for r in rows))
        for key, value in self.meta.items():
            self.assertEqual(self.p.marks[key], value)
        self.assertEqual(Tree(self.p).find("@U@").val("SOUR"), "@S@")

    def test_family(self):
        self.verify("before")
        text, marks, _ = deletion(self.p, "@F1@")
        self.p.change("delete", text, marks, critical="delete")
        self.verify("after")
        self.p.change(step=-1)
        self.verify("undo")
        self.p.change(step=1)
        self.verify("redo")
        self.p.save()
        self.p.db.close()
        self.p = Project(self.p.path)
        self.verify("reopen")

    def test_person(self):
        self.p.change("remove", self.p.s.replace("0 @X@ INDI\n1 NAME Other /Test/\n", ""))
        self.assertIsNone(Tree(self.p).find("@X@"))
        self.verify("person")

    def test_detach(self):
        tree = Tree(self.p)
        detach(tree, "@P@", "@F1@")
        self.p.change("detach", tree.text())
        self.verify("detach")

    def test_edit(self):
        self.p.change("rename", self.p.s.replace("Unrelated", "Renamed"))
        self.verify("edit")

    def test_merge(self):
        from app.merge import Plan
        plan = Plan(self.p, "@P@", "@X@")
        plan.preview("@P@", {k: ("A", "") for k in plan.fields})
        plan.commit(confirmed=True)
        self.verify("merge")
    def test_conflicting_destination_aborts(self):
        from app.check import check
        from app.core import parse
        text, marks, _ = deletion(self.p, "@F1@")
        key = next(r[-1] for r in check(parse(text), self.p.settings) if "UNKNOWN_A" in r[3])
        marks["note:" + key] = "conflicting review"
        before = self.p.head
        with self.assertRaises(ValueError):
            self.p.change("conflict", text, marks)
        self.assertEqual(self.p.head, before)
        self.p.save()
        self.verify("unchanged")

    def test_identical_details(self):
        self.p.change("same dates", self.p.s.replace("UNKNOWN_B", "UNKNOWN_A"))
        self.verify("same")
        text, marks, _ = deletion(self.p, "@F1@")
        self.p.change("delete", text, marks)
        self.verify("same_after")

