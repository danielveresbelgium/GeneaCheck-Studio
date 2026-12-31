import unittest
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from PySide6.QtWidgets import QApplication, QVBoxLayout
from app.forms import picker, chosen
from app.core import parse
from app.matching import profiles, candidates, weights
from app.project import Project, check
from app.ui import Window

app = QApplication.instance() or QApplication([])


class Resume(unittest.TestCase):
    def test_examples(self):
        def match(a="", b="", family="", **settings):
            text = f"0 @A@ INDI\n1 NAME Jo /Post/\n{a}0 @B@ INDI\n1 NAME Jo /Post/\n{b}{family}"
            return list(candidates(profiles(parse(text), settings), settings))

        same = "0 @F@ FAM\n1 HUSB @P@\n1 WIFE @Q@\n1 CHIL @A@\n1 CHIL @B@\n"
        different = same.replace("1 CHIL @B@", "0 @G@ FAM\n1 HUSB @R@\n1 WIFE @S@\n1 CHIL @B@")
        birth = "1 BIRT\n2 DATE 1 JAN 1800\n2 PLAC Gent\n"
        year = birth.replace("1 JAN ", "")
        baptism = "1 BAPM\n2 DATE 1 JAN 1800\n"
        self.assertFalse(match())
        self.assertFalse(match(baptism, baptism.replace("1800", "1802"), same))
        self.assertFalse(match(birth, birth.replace("1800", "1801"), same))
        self.assertFalse(match(year, year, different))
        self.assertFalse(match("1 DEAT\n2 DATE 1 JAN 1799\n", birth, same))
        self.assertTrue(match(birth, birth, same))
        self.assertTrue(match(year, birth, same))
        self.assertTrue(match(threshold=30))
        self.assertTrue(match(weights={next(iter(weights)): 55}))

    def test_invalidated_cache(self):
        p = self.project(4)
        p.results.clear()
        p.results.append((0, 1, "synthetic", "", "temporary"))
        with patch("app.project.check", wraps=check) as run:
            p.change("Review", marks={"note:test": "ok"})
            self.assertEqual(run.call_count, 1)
        self.assertEqual(p.results, check(parse(p.s), p.settings))
        other = Project(p.path)
        self.addCleanup(other.db.close)
        other.change("Review", marks={"note:test": "other"})
        with self.assertRaises(ValueError):
            p.change("Review", marks={"note:test": "stale"})
        p.load()
        self.assertEqual(p.marks["note:test"], "other")

    def test_picker(self):
        layout = QVBoxLayout()
        c = picker(layout, [("A", "Post, Jo · A")], "A")
        self.assertEqual(chosen(c), "A")
        c.completer().setCompletionPrefix("Jo Post")
        self.assertEqual(c.completer().completionCount(), 1)
        self.assertEqual(chosen(picker(layout, [], "missing")), "missing")

    def project(self, size):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        src = Path(tmp.name) / "sample.ged"
        src.write_text("0 HEAD\n1 GEDC\n2 VERS 7.0\n" + "".join(
            f"0 @I{i}@ INDI\n1 NAME Jane{i} /Post/\n" for i in range(size)) + "0 TRLR\n")
        p = Project(src.with_suffix(".gcs"), src)
        self.addCleanup(p.db.close)
        return p

    def test_reuse(self):
        p = self.project(4)
        with patch("app.project.check", wraps=check) as run:
            p.change("Review", marks={"note:test": "ok"})
            self.assertEqual(run.call_count, 0)
            p.change("Edit", s=p.s.replace("Jane0", "Janet"))
            self.assertEqual(run.call_count, 1)
            p.change(step=-1)
            self.assertIn("Jane0", p.s)
            p.change(step=1)
            self.assertIn("Janet", p.s)
            self.assertEqual(p.results, check(parse(p.s), p.settings))
            self.assertEqual(p.marks["note:test"], "ok")

    def test_people(self):
        w = Window()
        self.addCleanup(w.close)
        w.select(self.project(1100))
        w.nav.setCurrentRow(1)
        self.assertEqual(w.table.model().rowCount(), 1100)
        w.query.setText("Jane4")
        w.query.setText("Jane1099")
        self.assertEqual(w.table.currentRow(), -1)
        for _ in range(8):
            w.people_search.stop()
            w.search_people()
            if not w.people_search.isActive():
                break
        self.assertEqual(len(w.rows), 1)
        self.assertEqual(w.table.currentRow(), 0)
        self.assertIn("Jane1099", w.table.currentIndex().data())
        w.query.clear()
        w.nav.setCurrentRow(2)
        self.assertIsNone(w.people_search)
