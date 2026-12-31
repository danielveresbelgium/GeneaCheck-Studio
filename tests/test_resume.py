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
    def test_precise_dates_after_common_names(self):
        for tag in ("BIRT", "DEAT", "CHR"):
            text = "".join(
                f"0 @I{i}@ INDI\n1 NAME Jo /Post/\n1 {tag}\n2 DATE {1 if i in (0, 33) else 5} JAN 1800\n"
                for i in range(34))
            pairs = [(i, j) for i, j, *_ in candidates(profiles(parse(text), {}), {})]
            self.assertEqual(pairs.count((33, 0)), 1)

    def test_usable_name_and_weak_evidence(self):
        for first in ("//", "???"):
            text = f"0 @A@ INDI\n1 NAME {first}\n1 NAME Jo /Post/\n0 @B@ INDI\n1 NAME Jo /Post/\n"
            def pairs(extra):
                return list(candidates(profiles(parse(text.replace("Post/\n", "Post/\n" + extra)), {}), {}))
            self.assertTrue(pairs("1 BIRT\n2 DATE 1800\n"))
            self.assertFalse(pairs("1 OCCU Weaver\n1 SOUR @S@\n"))

    def test_stale_worker(self):
        from app.gui_task import calculate
        from concurrent.futures import CancelledError
        from PySide6.QtCore import QTimer
        w = Window()
        self.addCleanup(w.close)
        w.p = p = self.project(4)
        for action in (lambda: p.change("note", marks={"note:a": "x"}),
                       lambda: setattr(w, "p", None)):
            QTimer.singleShot(0, action)
            with self.assertRaises(CancelledError):
                calculate(w, lambda: "old")
        w.p = p
        QTimer.singleShot(0, p.db.close)
        with self.assertRaises(CancelledError):
            calculate(w, lambda: "old")
        w.p = None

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

    def test_genealogy(self):
        def match(a, b, family="", second="Jan /De Vos/"):
            text = f"0 @A@ INDI\n1 NAME Jan /De Vos/\n{a}0 @B@ INDI\n1 NAME {second}\n{b}{family}"
            return list(candidates(profiles(parse(text), {}), {}))

        family = ("0 @P@ INDI\n1 NAME Lea /Post/\n0 @Q@ INDI\n1 NAME Piet /De Vos/\n"
                  "0 @F@ FAM\n1 HUSB @Q@\n1 WIFE @P@\n1 CHIL @A@\n1 CHIL @B@\n")
        baptism = "1 CHR\n2 DATE 12 MAY 1810\n"
        death = "1 DEAT\n2 DATE 1811\n"
        birth = "1 BIRT\n2 DATE 1814\n"
        self.assertFalse(match(death, birth, family))
        self.assertFalse(match(baptism, baptism.replace("1810", "1813"), family))
        self.assertFalse(match("1 OCCU Weaver\n", "1 OCCU Weaver\n"))
        self.assertFalse(match("1 SOUR @S@\n", "1 SOUR @S@\n"))
        self.assertTrue(match(baptism, baptism.replace("CHR", "BAPM")))
        self.assertTrue(match(birth, birth, second="Johannes /De Vos/"))
        self.assertTrue(match(death, death))
        self.assertTrue(match(birth + death, birth))
        self.assertTrue(match(birth, birth + death))
        self.assertTrue(match(birth, birth.replace("1814", "ABT 1814")))
        self.assertTrue(match(baptism, baptism + "1 BAPM\n2 DATE 1 MAY 1815\n", family))
        self.assertTrue(match(death, birth.replace("1814", "ABT 1812"), family))

    def test_cancel_before_import(self):
        from concurrent.futures import CancelledError
        from app.work_progress import observer

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "cancel.gcs"
            def abort(stage, done, total):
                if stage == "task.match":
                    raise CancelledError()
            token = observer.set(abort)
            try:
                with self.assertRaises(CancelledError):
                    Project(path, Path("examples/welcome.ged"))
            finally:
                observer.reset(token)
            self.assertFalse(path.exists())

    def test_background_cancel_and_error(self):
        from concurrent.futures import CancelledError
        import threading
        import time
        from app.gui_task import calculate
        from app.work_progress import report
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QProgressDialog, QPushButton

        w = Window()
        self.addCleanup(w.close)
        owner = threading.get_ident()
        seen = []
        def work():
            seen.append(threading.get_ident())
            for i in range(500):
                report("task.check", i, 500)
                time.sleep(.002)
        def cancel():
            dialog = w.findChild(QProgressDialog)
            seen.append(dialog.maximum())
            dialog.findChild(QPushButton).click()
        QTimer.singleShot(170, cancel)
        with self.assertRaises(CancelledError):
            calculate(w, work)
        self.assertNotEqual(seen[0], owner)
        self.assertEqual(seen[1], 500)
        with self.assertRaises(ZeroDivisionError):
            calculate(w, lambda: 1 / 0)
        self.assertEqual(calculate(w, lambda: 42), 42)

    def test_revision_storage(self):
        import sqlite3
        p = self.project(3500)
        before = p.path.stat().st_size
        text = p.s
        p.change("Review", marks={"note:demo": "Één | 二"})
        self.assertLess(p.path.stat().st_size - before, len(text.encode()) * 1.3)
        p.change(step=-1)
        self.assertNotIn("note:demo", p.marks)
        p.change(step=1)
        self.assertEqual(p.marks["note:demo"], "Één | 二")
        self.assertEqual(p.db.execute("pragma integrity_check").fetchone()[0], "ok")
        self.assertEqual(p.db.execute("select content from revisions order by id").fetchall(),
                         [(text,), (text,)])
        def deny(action, table, *args):
            if action == sqlite3.SQLITE_INSERT and table == "revisions":
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK
        p.db.set_authorizer(deny)
        try:
            with self.assertRaises(sqlite3.DatabaseError):
                p.change("Fail", marks={})
        finally:
            p.db.set_authorizer(None)
        p.load()
        self.assertEqual(p.head, 2)
        self.assertEqual(p.marks["note:demo"], "Één | 二")

    def test_large_select(self):
        p = self.project(10000)
        w = Window()
        self.addCleanup(w.close)
        w.select(p)
        self.assertIs(w.p, p)
        self.assertEqual(len(w.tree.kind("INDI")), 10000)

    def test_large_review(self):
        from app.finding_table import FindingTable
        from app.widgets import t
        p = self.project(1050)
        p.change("Pair", s=p.s.replace("Jane1049 /Post/", "Jane0 /Post/").replace(
            "1 NAME Jane0 /Post/", "1 NAME Jane0 /Post/\n1 BIRT\n2 DATE 1832"))
        w = Window()
        self.addCleanup(w.close)
        w.select(p)
        w.nav.setCurrentRow(3)
        self.assertIsInstance(w.table, FindingTable)
        self.assertEqual([key[0] for key, values in w.rows], p.results)
        w.nav.setCurrentRow(4)
        self.assertEqual(len(w.rows), 1)
        self.assertEqual(w.table.model().index(0, 4).data(), t("ui.compare"))
        self.assertIn("1832", w.table.model().index(0, 2).data())
        w.query.setText("nobody")
        self.assertEqual(w.table.currentRow(), -1)
        self.assertFalse(w.rows)
        w.populate()
        self.assertEqual(w.table.model().rowCount(), 0)
        self.assertEqual(w.table.currentRow(), -1)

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
        c.addItems(["Other", "Third"])
        self.assertEqual(c.itemText(3), "Third")
        c.setItemData(3, "C")
        c.setCurrentIndex(3)
        self.assertEqual(chosen(c), "C")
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
        before = list(w.rows)
        w.sort_records(0)
        self.assertEqual(w.rows, before[::-1])
        self.assertEqual(w.table.currentIndex().data(), w.rows[0][1][0])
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
