"""Issue #3, strictly disposable projects."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import backups, branch, identity
from app.archive import document_path, save_document
from app.project import Project
from app.tree import Tree


GED = """0 HEAD
1 GEDC
2 VERS 7.0
0 @R@ INDI
1 FAMS @F@
1 FAMS @H@
0 @P@ INDI
1 FAMS @F@
0 @F@ FAM
1 HUSB @R@
1 WIFE @P@
1 MARR
2 DATE 1800
1 CHIL @A@
0 @H@ FAM
1 HUSB @R@
1 CHIL @B@
0 @A@ INDI
1 FAMC @F@
1 FAMS @G@
1 SOUR @S@
1 OBJE @M@
0 @B@ INDI
1 FAMC @H@
0 @G@ FAM
1 HUSB @A@
1 WIFE @Q@
1 CHIL @C@
0 @Q@ INDI
1 FAMS @G@
0 @C@ INDI
1 FAMC @G@
0 @U@ INDI
1 NAME Other /Test/
1 BIRT
2 DATE UNKNOWN_A
1 DEAT
2 DATE UNKNOWN_B
1 SOUR @S@
1 OBJE @M@
0 @S@ SOUR
1 TITL Shared
0 @M@ OBJE
1 FILE synthetic.jpg
0 TRLR
"""


class Branch(unittest.TestCase):
    def project(self, text=GED):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ged = Path(tmp.name) / "data.ged"
        ged.write_text(text, encoding="utf8", newline="")
        p = Project(ged.with_suffix(".gcs"), ged)
        self.addCleanup(p.db.close)
        return p

    def test_preview_and_options(self):
        p = self.project()
        before = p.db.total_changes
        plan = branch.preview(p, "@R@")
        self.assertEqual(plan.descendants, ("@A@", "@B@", "@C@"))
        self.assertEqual(plan.people, plan.descendants)
        self.assertEqual(plan.involved, ("@F@", "@G@", "@H@"))
        self.assertEqual(plan.families, ("@G@", "@H@"))
        self.assertIn(("@F@", "CHIL", "@A@"), plan.removed_links)
        self.assertEqual(branch.preview(p, "@R@", include_root=True).people,
                         plan.people + ("@R@",))
        self.assertEqual(branch.preview(p, "@R@", include_partners=True).people,
                         plan.people + ("@P@", "@Q@"))
        all_people = branch.preview(p, "@R@", include_root=True, include_partners=True)
        self.assertEqual(before, p.db.total_changes)
        self.assertFalse(backups.folder(p.path).exists())
        branch.execute(p, all_people, confirmed=True)
        self.assertEqual([r.id for r in Tree(p).kind("INDI")], ["@U@"])

    def test_reviews_backup_restore_and_history(self):
        p = self.project()
        marks = {}
        for *_, detail, key in p.results:
            if "UNKNOWN_" in detail:
                marks["note:" + key] = "review " + detail
                marks[key] = 1 if detail.endswith("A") else 2
        self.assertEqual(len(marks), 4)
        p.change("review", marks=marks)

        def verify(project, label):
            out = project.path.with_name(label + ".json")
            project.export(out)
            rows = json.loads(out.read_text(encoding="utf8"))["findings"]
            self.assertEqual(sum("UNKNOWN_" in item[3] for item in project.results), 2)
            for *_, detail, key in project.results:
                if "UNKNOWN_" in detail:
                    self.assertEqual(project.marks[key], 1 if detail.endswith("A") else 2)
                    self.assertTrue(any(detail in r.values() and "review " + detail in r.values()
                                        for r in rows))

        verify(p, "before")
        plan = branch.preview(p, "@R@")
        with patch.object(backups, "read_options", return_value=("off", "", False)):
            branch.execute(p, plan, confirmed=True)
        after = p.s
        self.assertTrue(after.endswith(GED[GED.index("0 @U@"):]))
        self.assertIn("1 MARR\n2 DATE 1800", after)
        self.assertTrue(set(plan.people + plan.families) <= set(p.marks["_retiredIds"]))
        verify(p, "after")
        [(snapshot, info)] = backups.entries(p.path)
        self.assertEqual(backups.checksum(snapshot), info["sha"])
        dest = p.path.with_name("restored.gcs")
        backups.restore(p.path, snapshot, dest)
        restored = Project(dest)
        self.addCleanup(restored.db.close)
        self.assertEqual((restored.s, restored.marks), (GED, marks))
        p.change(step=-1)
        self.assertEqual(p.s, GED)
        verify(p, "undo")
        with self.assertRaises(ValueError):
            branch.execute(p, plan, confirmed=True)
        p.change(step=1)
        self.assertEqual(p.s, after)
        verify(p, "redo")
        p.db.close()
        reopened = Project(p.path)
        self.addCleanup(reopened.db.close)
        verify(reopened, "reopen")
        self.assertEqual(reopened.s, after)
        self.assertFalse(identity.audit(reopened))

    def test_shared_and_external(self):
        text = GED.replace("1 FAMC @F@", "1 FAMC @F@\n1 FAMC @X@").replace(
            "0 @U@ INDI", "0 @X@ FAM\n1 HUSB @U@\n1 CHIL @A@\n0 @U@ INDI\n1 FAMS @X@")
        p = self.project(text)
        plan = branch.preview(p, "@R@", include_root=True, include_partners=True)
        self.assertEqual(plan.people, ("@B@",))
        self.assertIn("@C@", plan.protected)
        branch.execute(p, plan, confirmed=True)
        self.assertEqual(p.s, text.replace("1 FAMS @H@\n", "").replace(
            "0 @H@ FAM\n1 HUSB @R@\n1 CHIL @B@\n", "").replace("0 @B@ INDI\n1 FAMC @H@\n", ""))

    def test_partner_outside_branch(self):
        p = self.project(GED.replace("0 @Q@ INDI", "0 @X@ FAM\n1 WIFE @Q@\n0 @Q@ INDI\n1 FAMS @X@"))
        plan = branch.preview(p, "@R@", include_partners=True)
        self.assertIn("@Q@", plan.protected)
        self.assertEqual(plan.boundary_families, ("@X@",))
        self.assertNotIn("@Q@", plan.people)

    def test_block_unsafe_relationships(self):
        for text in (GED.replace("1 CHIL @A@", "1 CHIL @A@\n1 CHIL @A@"),
                     GED.replace("1 FAMC @G@", ""),
                     GED.replace("0 @U@ INDI", "0 @U@ INDI\n1 ASSO @C@"),
                     GED.replace("0 @C@ INDI", "0 @C@ INDI\n1 ASSO @U@"),
                     GED.replace("1 FAMS @H@", "1 FAMS @H@\n1 FAMC @G@").replace(
                         "1 CHIL @C@", "1 CHIL @C@\n1 CHIL @R@")):
            p = self.project(text)
            with self.assertRaises(ValueError):
                branch.preview(p, "@R@")
            self.assertEqual(p.head, 1)

    def test_cancel_wrong_project_stale(self):
        p = self.project()
        plan = branch.preview(p, "@R@")
        with self.assertRaises(PermissionError):
            branch.execute(p, plan)
        with self.assertRaises(ValueError):
            branch.execute(self.project(), plan, confirmed=True)
        p.change("review", marks={"test": 1})
        with self.assertRaises(ValueError):
            branch.execute(p, plan, confirmed=True)
        self.assertEqual(p.s, GED)
        self.assertFalse(backups.folder(p.path).exists())

    def test_research_link(self):
        p = self.project()
        p.change("task", marks={"_research": {"tasks": {"a": {"target": "@C@"}}}})
        with self.assertRaisesRegex(ValueError, "branch.research_link"):
            branch.preview(p, "@R@")
        self.assertEqual(p.research["tasks"]["a"]["target"], "@C@")

    def test_external_revision(self):
        p = self.project()
        plan = branch.preview(p, "@R@")
        other = Project(p.path)
        self.addCleanup(other.db.close)
        other.change("external", marks={"review": 1})
        with self.assertRaises(ValueError):
            branch.execute(p, plan, confirmed=True)
        other.save()
        self.assertEqual(other.s, GED)

    def test_wrong_snapshot(self):
        p = self.project()
        old = backups.create(p.path, "protective", "test")
        p.change("review", marks={"review": 1})
        plan = branch.preview(p, "@R@")
        with patch.object(backups, "create", return_value=old):
            with self.assertRaises(ValueError):
                branch.execute(p, plan, confirmed=True)
        p.save()
        self.assertEqual(p.s, GED)

    def test_managed_document(self):
        p = self.project()
        source = p.path.with_name("synthetic.txt")
        source.write_bytes(b"synthetic evidence")
        save_document(p, "", {"links": ["@U@"]}, source, managed=True)
        branch.execute(p, branch.preview(p, "@R@"), confirmed=True)
        [(snapshot, _)] = backups.entries(p.path)
        saved = Project(snapshot, readonly=True)
        self.addCleanup(saved.db.close)
        for project in (p, saved):
            [item] = project.research["documents"].values()
            self.assertEqual(item["links"], ["@U@"])
            self.assertEqual(document_path(project, item).read_bytes(), source.read_bytes())

    def test_bad_backup_and_rollback(self):
        p = self.project()
        plan = branch.preview(p, "@R@")
        with patch.object(backups, "checksum", side_effect=["ok", "bad"]):
            with self.assertRaises(ValueError):
                branch.execute(p, plan, confirmed=True)
        with patch.object(branch, "_integrity", side_effect=[None, ValueError("staged")]):
            with self.assertRaisesRegex(ValueError, "staged"):
                branch.execute(p, plan, confirmed=True)
        p.save()
        self.assertEqual((p.s, p.head, len(p.history())), (GED, 1, 1))
        self.assertFalse(p.db.in_transaction)
