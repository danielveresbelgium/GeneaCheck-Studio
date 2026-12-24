import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
from app.core import Line
from app.project import Project
from app.tree import Tree
from app.merge import Plan
from app.record_edit import deletion, edited
from app.kinship import card_color
from app.i18n import translate


class Patch101(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        src = Path(folder.name) / "fixture.ged"
        text = Path("examples/branches.ged").read_text()
        for i in (1, 2):
            key = f"0 @I{i}@ INDI"
            text = text.replace(key, key + f"\n1 CHAN\n2 DATE {i} MAY 2026\n3 TIME 09:00:0{i}\n2 NOTE Audit {i}\n1 _UID ID{i}\n1 RIN {i}")
        src.write_text(text.replace("0 @F2@ FAM", "0 @F2@ FAM\n1 MARR\n2 DATE 1874"))
        self.p = Project(src.with_suffix(".gcs"), src)
        self.addCleanup(self.p.db.close)

    def history(self, old):
        p = self.p
        changed = p.s
        p.change(step=-1)
        self.assertEqual(p.s, old)
        p.change(step=1)
        self.assertEqual(p.s, changed)

    def test_delete(self):
        p = self.p
        old = p.s
        text, marks, warning = deletion(p, "@F2@")
        self.assertIn("MARR", warning)
        self.assertIn("SOUR @S1@", warning)
        p.change("delete", text, marks)
        self.assertNotIn("@F2@", p.s)
        self.assertEqual(len(Tree(p).kind("INDI")), 9)
        for value in ("0 @S1@ SOUR", "BIRT", "1 FAMS @F3@", "1 FAMC @F1@", "3 PAGE 12"):
            self.assertIn(value, p.s)
        self.history(old)

    def test_merge_and_rollback(self):
        p = self.p
        old = p.s
        plan = Plan(p, "@I1@", "@I2@")
        plan.preview("@I2@", {k: ("manual", "15 MAR 1850") if k[1] == "DATE" else ("A", "") for k in plan.fields})
        self.assertIn("09:00:01", str(plan.loss))
        with patch.object(plan, "verify", side_effect=ValueError("rollback")):
            with self.assertRaises(ValueError):
                plan.commit(True)
        p.load()
        self.assertEqual(p.s, old)
        plan.commit(True)
        for value in ("15 MAR 1850", "09:00:02", "Audit 1", "Audit 2", "3 PAGE 12", "3 PAGE 24",
                      "1 OBJE @M@", "1 FAMS @F2@", "1 FAMS @F3@", "John /de Vries/", "Johannes /de Vries/"):
            self.assertIn(value, p.s)
        self.assertEqual(p.s.count("1 CHAN"), 1)
        self.assertEqual(p.s.count("1 CHIL @I2@"), 1)
        self.history(old)

    def test_family_editor(self):
        p = self.p
        old = p.s
        i = Tree(p).find("@F2@").i
        lines = list(p.rs[i])
        for raw in ("0 TRLR", "1 CHIL @missing@", "1 CHIL @I1@", "3 NOTE bad"):
            with self.assertRaises(ValueError):
                edited(p, i, lines + [Line(raw+"\n", 0)], None)
        text = edited(p, i, lines + [Line("1 CHIL @I9@\n", 0)], None)
        p.change("edit", text)
        self.assertEqual(Tree(p).find("@I9@").val("FAMC"), "@F2@")
        self.assertIn("_ANNOTATION Child", p.s)
        self.history(old)

    def test_person_editor(self):
        p = self.p
        i = Tree(p).find("@I9@").i
        text = edited(p, i, list(p.rs[i]) + [Line("1 FAMC @F2@\n", 0)], None)
        self.assertIn("1 CHIL @I9@", text)

    def test_display(self):
        for dark in (True, False):
            self.assertEqual(len({card_color(v, dark) for v in ("M","F","U")}), 3)
            self.assertEqual(card_color("", dark), card_color("X", dark))
        for code, label in (("en","Husband"), ("nl","Echtgenoot")):
            self.assertEqual(translate("edit.HUSB", code), label)
