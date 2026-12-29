"""Synthetic identity lifecycle checks for #5."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from test_research import fixture
from app import research
from app.project import Project
from app.merge import Plan
from app.expansion import propose, validate
from app.tree import Tree
from app.network import insert

GED = """0 HEAD
1 GEDC
2 VERS 7.0
0 @I1@ INDI
1 NAME Thomas /Bennett/
1 BIRT
2 DATE 1800
0 @I2@ INDI
1 NAME Thomas /Bennett/
1 BIRT
2 DATE 1800
0 TRLR
"""


class Lifecycle(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        g = Path(tmp.name) / "synthetic.ged"
        g.write_text(GED, newline="")
        self.p = Project(g.with_suffix(".gcs"), g)
        self.addCleanup(lambda: self.p.db.close())
        self.p._synchronous = True
        self.row = fixture(self.p, "OCCU", "labourer") | {"target": "@I2@"}

    def merge(self):
        research.review(self.p, [self.row])
        research.preview(self.p, [0])
        plan = Plan(self.p, "@I1@", "@I2@")
        plan.preview("@I1@", {k: ("A", "") for k in plan.fields})
        plan.commit(confirmed=True)

    def add(self):
        tree, key = propose(self.p, "", people=[dict(first="Thomas", last="Bennett", BIRT="1950")])
        self.p.change("add", validate(tree)[0])
        return key

    def test_namesake(self):
        self.merge()
        self.add()
        with self.assertRaises((ValueError, KeyError)):
            research.preview(self.p, [0])
        self.assertEqual(self.p.marks["_discoveries"][0]["target"], "@I2@")

    def test_reopen(self):
        self.merge()
        self.p.db.close()
        self.p = Project(self.p.path)
        self.assertNotEqual(self.add(), "@I2@")

    def test_fork(self):
        key = self.add()
        self.p.change(step=-1)
        self.p.change("different history")
        self.assertNotEqual(self.add(), key)

    def test_rejected_direct_reuse(self):
        self.merge()
        with self.assertRaises(ValueError):
            self.p.change("reuse", GED)

    def test_same_id_changed_birth(self):
        research.review(self.p, [self.row])
        self.p.change("replace birth", self.p.s.replace("1800", "1950"))
        with self.assertRaises(ValueError):
            research.preview(self.p, [0])

    def test_other_records(self):
        extra = "".join(f"0 @{x}1@ {tag}\n" for x, tag in zip("FSRON", ["FAM","SOUR","REPO","OBJE","NOTE"]))
        text = GED.replace("0 TRLR", extra+"0 TRLR")
        self.p.change("add", text)
        self.p.change("remove", GED)
        for tag in ("FAM", "SOUR", "REPO"):
            self.assertNotEqual(insert(Tree(self.p), tag).id, "@"+tag[0]+"1@")
        with self.assertRaises(ValueError):
            self.p.change("reuse", text)

    def test_acceptance_and_commit_recheck(self):
        research.review(self.p, [self.row | {"status": "Pending"}])
        self.p.change("identity changes", self.p.s.replace("1800", "1950"))
        with self.assertRaises(ValueError):
            research.review(self.p, [self.row])
        self.p.change(step=-1)
        research.review(self.p, [self.row])
        plan = research.preview(self.p, [0])
        self.p.change("identity changes", self.p.s.replace("1800", "1950"))
        with self.assertRaises(ValueError):
            research.commit(self.p, [0], plan, True, True)
        self.assertNotIn("OCCU", self.p.s)

    def test_legacy_readonly(self):
        from app.identity import audit
        self.p.change("legacy", marks={"_discoveries": [self.row]})
        start = self.p.path.read_bytes()
        with self.assertRaises(ValueError):
            research.preview(self.p, [0])
        with self.assertRaises(ValueError):
            research.review(self.p, [self.row | {"verification": "edited"}])
        legacy = Project(self.p.path, readonly=True)
        try:
            self.assertEqual(audit(legacy), [{"reason": "unverified_discovery", "index": 0}])
        finally:
            legacy.db.close()
        self.assertEqual(start, self.p.path.read_bytes())

    def test_merge_audit_undo_redo(self):
        from app.identity import audit
        self.merge()
        self.assertEqual(self.p.marks["merge:3"]["removed"], "@I2@")
        self.assertEqual(self.p.marks["merge:3"]["retained"], "@I1@")
        self.assertTrue(audit(self.p))
        self.p.change(step=-1)
        self.assertFalse(audit(self.p))
        research.preview(self.p, [0])
        self.p.change(step=1)
        self.assertTrue(audit(self.p))
        with self.assertRaises(ValueError):
            research.preview(self.p, [0])

    def test_snapshot_reserves_ids(self):
        from app import backups
        self.merge()
        snapshot = backups.create(self.p.path, "manual", "test")
        destination = self.p.path.with_name("restored.gcs")
        backups.restore(self.p.path, snapshot, destination)
        restored = Project(destination)
        try:
            self.assertNotEqual(insert(Tree(restored), "INDI").id, "@I2@")
            with self.assertRaises(ValueError):
                research.preview(restored, [0])
            ged = destination.with_suffix(".ged")
            restored.export(ged)
            self.assertEqual(ged.read_bytes(), self.p.s.encode())
        finally:
            restored.db.close()

    def test_rollback(self):
        before = self.p.head
        with self.assertRaises(ZeroDivisionError):
            self.p.change("fault", GED.replace("@I2@", "@I3@"), verify=lambda _: 1/0)
        self.p.save()
        self.assertEqual(self.p.head, before)
        self.assertEqual(self.p.s, GED)
        self.assertEqual(self.add(), "@I3@")

    def test_local_command(self):
        import json
        import subprocess
        import sys
        self.merge()
        before = self.p.path.read_bytes()
        result = subprocess.run([sys.executable, "-B", "-m", "app.identity", str(self.p.path)],
                                capture_output=True, check=True)
        self.assertEqual(json.loads(result.stdout)[0]["reason"], "unverified_discovery")
        self.assertEqual(before, self.p.path.read_bytes())

    def test_legacy_reappearance(self):
        from app.identity import audit
        self.merge()
        # Emulate an older writer in this disposable database only.
        with self.p.db as db:
            db.execute("insert into revisions select 4,stamp,label,?,marks,settings from revisions where id=3",
                       (GED.replace("1800", "1950"),))
            db.execute("update meta set head=4")
        self.p.load()
        self.assertIn({"reason": "reused_id", "id": "@I2@"}, audit(self.p))
        with self.assertRaises(ValueError):
            research.preview(self.p, [0])

    def test_identical_reintroduced_record(self):
        self.merge()
        with self.p.db as db:
            db.execute("insert into revisions select 4,stamp,label,?,marks,settings from revisions where id=3", (GED,))
            db.execute("update meta set head=4")
        self.p.load()
        with self.assertRaises(ValueError):
            research.preview(self.p, [0])

    def test_family_and_parent_binding(self):
        self.p.change("family", GED.replace("0 TRLR", "0 @F1@ FAM\n0 TRLR"))
        proposal = self.row | {"status":"Pending", "family":"@F1@", "parent_id":"@I1@"}
        research.review(self.p, [proposal])
        self.p.change("remove family", GED)
        with self.assertRaises(ValueError):
            research.review(self.p, [proposal | {"status":"Accepted"}])
        self.assertNotEqual(insert(Tree(self.p), "FAM").id, "@F1@")
