from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QMenu, QMessageBox
from PySide6.QtCore import Qt, QPoint
from app import research as r, assistant, widgets
from app.graph import tree_actions
from app.relations import Families
from app.ordering import display
from app.ui import Project, Window, Tree
from app.discoveries import report, source, record_url
from test_research import fixture

app = QApplication.instance() or QApplication([])


class Workflow(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "synthetic.gcs"
        self.p = Project(self.path, Path("examples/welcome.ged"))
        self.addCleanup(lambda: self.p.db.close())
        self.original = self.p.s

    def window(self, page):
        self.w = w = Window()
        widgets.nl = False
        w.select(self.p)
        w.nav.setCurrentRow(page)
        self.addCleanup(w.close)
        return w

    def test_names(self):
        for raw, expected in [
            ("Zoë Léa /De Rijck/", "De Rijck, Zoë Léa"),
            ("Éva /Bondt/\n2 SPFX De", "De Bondt, Éva"),
            ("Jean Baptiste", "Jean Baptiste"),
            ("/Aerts/", "Aerts"),
            ("", ""),
            ("Léa\n2 GIVN Léa\n2 SURN Buyle", "Buyle, Léa"),
        ]:
            text = self.original.replace("Thomas /Bennett/", raw)
            self.p.change("Synthetic", text)
            tree = Tree(self.p)
            self.assertEqual(display(tree.find("@A@").get("NAME")), expected)
            self.assertEqual(tree.text(), text)

    def test_search_people_and_family(self):
        w = self.window(1)
        for q in ("Thomas Bennett", "Bennett Thomas", "Thomas /Bennett/", "Bennett, Thomas", "Nell Bennett", "Bennett, Nell"):
            w.query.setText(q)
            self.assertEqual(len(w.rows), 1)
        w.nav.setCurrentRow(2)
        for q in ("Alice Walker", "Walker, Alice"):
            w.query.setText(q)
            self.assertEqual(w.rows[0][1][0], "Bennett, Thomas & Walker, Alice")
        self.assertEqual(self.p.s, self.original)

    def test_menu_research(self):
        w = self.window(8)
        menu = QMenu()
        self.assertEqual(
            list(tree_actions(menu).values()),
            [
                2,
                0,
                1,
                3,
                4,
                5,
                "siblings",
                "father",
                "mother",
                "parents",
                "partner",
                "child",
                "sibling",
                "link",
                "join",
                "research",
                9,
                "remove",
                "delete",
            ],
        )
        self.assertEqual(sum(a.isSeparator() for a in menu.actions()), 5)

        class Menu(QMenu):
            def exec(self, pos):
                return next(a for a in self.actions() if a.text() == "AI Research")

        with patch("app.graph.QMenu", Menu), patch.object(assistant, "launch") as start:
            w.graph.menu(w.tree.find("@A@").i, QPoint())
            start.assert_called_once_with(w, "@A@")

    def test_siblings_context(self):
        text = self.original.replace(
            "0 TRLR",
            "0 @G@ FAM\n1 HUSB @A@\n1 WIFE @D@\n1 CHIL @H@\n0 @H@ INDI\n1 NAME Pat /Test/\n1 FAMC @G@\n1 FAMS @Bad@\n0 TRLR",
        )
        self.p.change("synthetic", text)
        tree = Tree(self.p)
        peers = Families(tree).siblings(tree.find("@C@"))
        self.assertEqual(
            {m.id: v for m, v in peers.items()},
            {"@E@": "full sibling", "@H@": "half sibling"},
        )
        ctx = r.context(self.p, "@C@", 1, True)[0]
        self.assertIn("Bennett, Nell", ctx["names"])
        self.assertIn("1881", str(ctx["families"]))
        self.assertEqual(
            {v["role"] for v in ctx["relations"]},
            {"parent", "full sibling", "half sibling"},
        )
        self.assertIn("FAMS", r.context(self.p, "@H@", 0, True)[0]["unresolved"])
        self.assertIn("withheld", str(r.context(self.p, "@A@")))
        self.assertIn("Walker, Alice", str(r.context(self.p, "@A@", 1)))
        self.assertNotIn("Walker, Alice", str(r.context(self.p, "@A@")))

    def test_one_way_and_duplicate(self):
        self.p.change("one way", self.original.replace("1 WIFE @B@\n", ""))
        self.assertIn("Walker, Alice", str(r.context(self.p, "@A@", 1)))
        item = fixture(self.p, "spouse", "Alice Walker") | dict(slot="HUSB")
        item["claim"]["quote"] = item["original"]["quote"] = item["evidence"][
            "text"
        ] = "Whitby, Alice Walker and Thomas"
        r.review(self.p, [item])
        with self.assertRaisesRegex(ValueError, "already recorded"):
            r.preview(self.p, [0])

    def test_filters_and_deletion(self):
        row = fixture(self.p)
        rows = [
            row | dict(operation="a", researchDate="2025-01-01"),
            row
            | dict(
                operation="a",
                target="@B@",
                status="Rejected",
                researchDate="2026-01-01",
            ),
            row | dict(status="Pending", operationOutcome="cancelled"),
        ]
        r.review(self.p, rows)
        v = self.window(12).discoveries
        self.assertIn("Bennett, Thomas", v.detail.toPlainText())
        self.assertNotIn("@A@", v.detail.toPlainText())
        v.search.setText("Alice Walker")
        self.assertEqual(v.table.rowCount(), 1)
        v.search.clear()
        v.table.sortItems(4, Qt.AscendingOrder)
        self.assertEqual(v.table.item(0, 4).text(), "2025-01-01")
        v.status.setCurrentIndex(3)
        self.assertEqual(v.table.rowCount(), 1)
        v.status.setCurrentIndex(0)
        v.outcome.setCurrentIndex(8)
        self.assertEqual(v.table.rowCount(), 1)
        self.assertFalse(v.buttons["accept"].isEnabled())
        self.assertFalse(v.buttons["import"].isEnabled())
        with patch.object(QMessageBox, "question", return_value=QMessageBox.No):
            v.buttons["all"].click()
            self.assertEqual(v.rows, rows)
        with patch.object(QMessageBox, "question", return_value=QMessageBox.Yes):
            v.buttons["selected"].click()
            self.assertEqual(v.rows, rows[:2])
            self.assertEqual(r.removal(v.rows, "operation", {0}), {0, 1})
            v.buttons["rejected"].click()
            self.assertEqual(v.rows, rows[:1])
            v.buttons["all"].click()
            self.assertEqual(v.rows, [])
        self.assertEqual(self.p.s, self.original)

    def test_audit_undo_reopen(self):
        p = self.p
        r.review(p, [fixture(p)])
        r.commit(p, [0], r.preview(p, [0]), True, True)
        saved = p.s
        r.delete_results(p, {0}, p.head)
        p.db.close()
        self.p = p = Project(self.path)
        self.assertEqual(p.marks["_discoveries"], [])
        self.assertEqual(p.marks["_importedResearch"][0]["status"], "Imported")
        self.assertEqual(saved, p.s)
        p.change(step=-1)
        self.assertEqual(p.marks["_discoveries"][0]["status"], "Imported")
        self.assertEqual(saved, p.s)

    def test_legacy_and_access(self):
        row = fixture(self.p)
        e = row["evidence"]
        e.update(
            name="AGATHA",
            repository="AGATHA",
            reference="",
            url="https://agatha.arch.be",
        )
        self.assertFalse(record_url(e))
        self.assertEqual(source(e), "—")
        tree = Tree(self.p)
        self.assertNotIn(e["access"], report(tree, Families(tree), row))
        self.assertEqual(r.outcome(row), "insufficient")
        for method in ("index", "manual_required", "local", "search", "none"):
            e.update(method=method)
            self.assertFalse(r.grade(row).startswith("Supported"))
        for code in (
            "empty",
            "insufficient",
            "conflict",
            "manual",
            "cancelled",
            "failed",
            "unavailable",
        ):
            item = row | dict(operationOutcome=code)
            self.assertEqual(r.outcome(item), code)
            r.review(self.p, [item])
            with self.assertRaises(ValueError):
                r.preview(self.p, [0])
