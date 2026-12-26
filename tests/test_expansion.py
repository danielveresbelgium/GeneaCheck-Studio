import tempfile, unittest
from pathlib import Path
from app.project import Project
from app.tree import Tree
from app.expansion import propose, detach, erase, validate
from app.graph import Creation, choices
from app.ui import Window, QApplication
from app.expansion_checks import exercise
from app.archive import update
from app import widgets


class Expansion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.dir = Path(temp.name)
        self.src = self.dir / "original.ged"
        self.src.write_text(
            "0 HEAD\n1 GEDC\n2 VERS 7.0\n0 @A@ INDI\n1 NAME Ada /Hart/\n1 BIRT\n2 DATE 1860\n1 _KEEP custom\n0 @S@ SOUR\n1 TITL Register\n0 TRLR\n"
        )
        self.p = Project(self.dir / "db", self.src)
        self.addCleanup(lambda: self.p.db.close())

    def add(self, rel="", *people, x="@A@", f="", **kw):
        t, key = propose(self.p, rel, x, f, people, **kw)
        s, w = validate(t)
        h = self.p.head
        self.p.change(rel, s)
        self.assertEqual(self.p.head, h + 1)
        self.assertFalse(any("reciprocal" in a[2] for a in self.p.results))
        return key

    def test_partial(self):
        x = self.add("", {})
        y = self.add(
            "",
            dict(
                first="Ben",
                BIRT="about 1800",
                BAPM="1801",
                DEAT="before 1880",
                BURIplace="Hull",
                RESI="York",
                alt="Benny;B.",
                sources=["@S@"],
            ),
        )
        self.assertNotEqual(x, y)
        self.assertIn("ABT 1800", self.p.s)
        self.assertEqual(len(Tree(self.p).find(y).all("NAME")), 3)

    def test_father_mother(self):
        father = self.add("father", dict(first="Henry"), ped="BIRTH")
        mother = self.add("mother", dict(first="Mia"), f="@F1@")
        t = Tree(self.p)
        self.assertEqual(t.edges(), {(father, "@A@"), (mother, "@A@")})
        self.assertIn("PEDI BIRTH", self.p.s)
        self.assertNotIn("MARR", self.p.s)
        with self.assertRaises(ValueError):
            self.add("mother", {}, f="@F1@")

    def test_pair_undo_reopen(self):
        s = self.p.s
        self.add("parents", {}, {}, ped="ADOPTED")
        expected = self.p.s
        self.assertIn("PEDI ADOPTED", expected)
        self.p.change(step=-1)
        self.assertEqual(self.p.s, s)
        path = self.p.path
        self.p.db.close()
        self.p = Project(path)
        self.p.change(step=1)
        self.assertEqual(self.p.s, expected)

    def test_family(self):
        other = self.add("", dict(first="Jo"))
        f = self.add("family", other)
        self.add("join", f=f, ped="FOSTER")
        self.assertIn((other, "@A@"), Tree(self.p).edges())
        self.assertIn("PEDI FOSTER", self.p.s)

    def test_partners(self):
        b = self.add("partner", dict(first="B"))
        self.assertNotIn("MARR", self.p.s)
        self.add(
            "spouse",
            {},
            events={"MARR": "1880", "MARRplace": "York", "DIV": "1900", "sep": "1890"},
        )
        self.add("spouse", b, events={"MARR": "1910"})
        self.assertEqual(self.p.s.count("1 MARR"), 2)
        self.assertEqual(len(Tree(self.p).find("@A@").all("FAMS")), 3)
        w = Window()
        w.select(self.p)
        d = Creation(w, "@A@", "child")
        self.assertEqual(d.fam.currentIndex(), -1)
        d.close()
        w.close()

    def test_siblings(self):
        father = self.add("parents", {}, {})
        self.add("sibling", {}, f="@F1@", ped="ADOPTED")
        h = self.add("sibling", {}, f="half:" + father)
        self.assertEqual([x for x, c in Tree(self.p).edges() if c == h], [father])
        self.assertEqual(len(Tree(self.p).find("@A@").all("FAMC")), 2)

    def test_cycle_self_duplicate(self):
        child = self.add("child", dict(first="Clara"))
        before = self.p.s
        for args in [dict(x=child), dict(x="@A@"), dict(x="@A@", f="@F1@")]:
            with self.assertRaises(ValueError):
                self.add("child", child if "f" in args else "@A@", **args)
        self.assertEqual(before, self.p.s)

    def test_detach_delete_roundtrip(self):
        original = self.src.read_bytes()
        b = self.add("partner", dict(first="Ann", sources=["@S@"]))
        c = self.add("child", {}, f="@F1@", ped="FOSTER")
        t = Tree(self.p)
        t.find(c).add("NOTE", "Edited")
        detach(t, b, "@F1@")
        self.p.change("detach", validate(t)[0])
        self.assertTrue(Tree(self.p).find(b))
        self.p.change("erase", validate(erase(self.p, b))[0])
        self.assertNotIn(b, self.p.s)
        self.assertIn("0 @S@ SOUR", self.p.s)
        out = self.dir / "new.ged"
        self.p.export(out)
        q = Project(self.dir / "again", out)
        try:
            self.assertEqual(q.s, self.p.s)
            self.assertIn("_KEEP custom", q.s)
            self.assertIn("PEDI FOSTER", q.s)
        finally:
            q.db.close()
        self.assertEqual(self.src.read_bytes(), original)

    def test_research_guard(self):
        update(self.p, "tasks", "", {"target": "@A@", "title": "Search"}, "task")
        with self.assertRaises(ValueError):
            erase(self.p, "@A@")

    def test_warning(self):
        t, _ = propose(
            self.p,
            "father",
            "@A@",
            people=[dict(first="Ada", last="Hart", BIRT="1857")],
        )
        self.assertTrue(any("Young parent" in v[2] for v in validate(t)[1]))
        self.add("", dict(first="Ann", last="Ash"))
        w = Window()
        w.select(self.p)
        d = Creation(w)
        d.inputs[0].setText("Ada")
        d.inputs[1].setText("Hart")
        self.assertTrue(d.warning.text())
        self.assertTrue(choices(w.tree)[0][1].startswith("Ash, Ann"))
        d.close()
        w.close()

    def test_actions_dispatch(self):
        from app import graph
        from unittest.mock import patch
        from PySide6.QtCore import QPoint

        w = Window()
        self.addCleanup(w.close)
        w.select(self.p)
        w.nav.setCurrentRow(8)
        g = w.graph
        keys = list(graph.tree_actions(graph.QMenu(w)).values())
        self.assertEqual(len(set(keys)), 19)

        class Picker(graph.QMenu):
            def exec(self, pos):
                return [a for a in self.actions() if not a.isSeparator()][index]

        for index, key in enumerate(keys):
            with self.subTest(key=key), patch.object(graph,"QMenu",Picker), patch.object(
                    graph,"QMessageBox") as messages, patch("app.assistant.run") as research:
                target = {1:"edit",2:"setRoot",3:"setRoot",4:"setRoot",5:"setRoot",9:"review"}.get(key,"expand")
                with patch.object(g,target) as dispatch:
                    g.menu(g.root, QPoint(10,10))
                    if key in (0,"siblings"):
                        messages.information.assert_called_once()
                    elif key=="research":
                        research.assert_called_once()
                    elif target=="expand":
                        dispatch.assert_called_once_with(g.root,key)
                    else:
                        dispatch.assert_called_once()

    def test_gui(self):
        w = Window()
        w.select(Project(self.dir / "gui", w.examplePath()))
        w.show()
        try:
            exercise(w, self.dir)
        finally:
            w.p.db.close()
            w.close()

    def test_dutch_dark_family_and_editor(self):
        from app.graph import action, Form
        from app.widgets import QPushButton, QMessageBox
        from PySide6.QtCore import QTimer

        w = Window()
        old = widgets.nl
        self.addCleanup(setattr, widgets, "nl", old)
        widgets.nl = True
        w.dark = True
        w.select(self.p)
        w.show()

        def click(obj, caption):
            next(
                b for b in obj.findChildren(QPushButton) if b.text() == caption
            ).click()

        def populate():
            d = self.app.activeModalWidget()
            if isinstance(d, Creation):
                d.inputs[0].setText("Petra" + str(self.p.head))
                d.submit.click()
                if not d.result():
                    d.reject()
            elif d:
                d.reject()

        w.nav.setCurrentRow(2)
        QTimer.singleShot(60, populate)
        click(w, "+ Gezin")
        self.assertEqual(self.p.head, 2)
        w.table.selectRow(0)
        QTimer.singleShot(60, populate)
        click(w, "Kind toevoegen")
        self.assertEqual(self.p.head, 3)
        f = Form(w, w.tree.find("@I1@").i)
        f.show()
        QTimer.singleShot(60, populate)
        click(f, "Kind toevoegen")
        self.assertEqual(self.p.head, 4)
        self.assertEqual(len(Tree(self.p).find("@F1@").all("CHIL")), 2)
        from unittest.mock import patch
        with patch.object(QMessageBox, "exec", return_value=QMessageBox.Yes), patch.object(QMessageBox, "warning") as warn:
            action(w, "@I2@", "delete")
            self.assertIn("@F1@", str(warn.call_args))
        tree = Tree(self.p)
        detach(tree, "@I2@", "@F1@")
        self.p.change("detach", validate(tree)[0])
        for response in (QMessageBox.Cancel, QMessageBox.Yes):
            QTimer.singleShot(
                50, lambda: self.app.activeModalWidget().button(response).click()
            )
            action(w, "@I2@", "delete")
            self.assertEqual(
                bool(Tree(self.p).find("@I2@")), response == QMessageBox.Cancel
            )
        self.p.change(step=-1)
        self.assertIsNotNone(Tree(self.p).find("@I2@"))
        w.close()
