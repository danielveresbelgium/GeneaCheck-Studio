import json, tempfile, unittest, sys
from pathlib import Path
from app.api import Core, ALL, Submission, Evidence
from app.project import Project


class API(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / "demo.gcs"
        src = self.path.with_suffix(".ged")
        src.write_text(
            "0 HEAD\n1 GEDC\n2 VERS 7.0\n0 @A@ INDI\n1 NAME Zoë /Hart/\n1 NAME Z /Hart/\n1 DEAT\n2 DATE ABT 1900\n1 FAMS @F@\n1 _KEEP custom\n0 @F@ FAM\n1 WIFE @A@\n1 CHIL @B@\n0 @B@ INDI\n1 NAME Ada /Hart/\n1 FAMC @F@\n0 @S@ SOUR\n1 TITL Book\n0 TRLR\n",
            encoding="utf8",
        )
        with Core(self.path, ALL, gedcom=src) as c:
            self.assertTrue(c.integrity())

    def submit(self):
        with Core(self.path) as c:
            self.assertEqual(c.search("Zoë")[0]["id"], "@A@")
            self.assertEqual(c.relatives("@A@", "child")[0]["id"], "@B@")
            json.dumps(c.context("@A@"))
            quote = "Zoë Hart, daughter of Peter Hart"
            evidence = Evidence(
                "Register",
                "p.3",
                quote,
                "Original historical record",
                "2026-12-22",
                status="accessed",
                origin="record",
            )
            c.submit(
                Submission(
                    "@A@",
                    "Father",
                    "fixture",
                    "2026-12-22",
                    evidence,
                    dict(
                        kind="father",
                        value="Peter Hart",
                        quote=quote,
                        identity="Matches child",
                    ),
                )
            )
            self.assertEqual(c.discoveries()[0]["status"], "Pending")
            self.assertFalse(self.path.with_name("demo.gcs.backups").exists())
            for fn in [
                lambda: c.prepare("delete", id="@A@"),
                lambda: c.review(0, 2, "Accepted", "ok"),
                lambda: c.apply("fake"),
                c.backup,
            ]:
                self.assertRaises(PermissionError, fn)

    def test_import(self):
        self.submit()
        with Core(self.path, ALL) as c:
            c.review(0, 2, "Accepted", "Verified register and identity")
            plan = c.prepare("import", indices=[0], revision=3)
            self.assertRaises(ValueError, c.approve, plan | dict(diff="edited"))
            token = c.approve(plan, resolve=True)
            c.apply(token)
            self.assertRaises(KeyError, c.apply, token)
            self.assertEqual(len(c.relatives("@B@", "parent", 2)), 2)
            self.assertEqual(c.audit()[-1]["revision"], 4)
            self.assertEqual(c.discoveries()[0]["status"], "Imported")
            self.assertEqual(len(c.backups()), 1)
            c.prepare_restore(c.backup())
            self.assertTrue(any(c.citations(s["id"]) for s in c.search(tag="SOUR")))
            c.export(self.path.with_name("out.ged"))
            self.assertIn(
                "_KEEP custom", self.path.with_name("out.ged").read_text("utf8")
            )
            json.dumps([c.validate(), c.duplicates(), c.workspace()])
        p = Project(self.path)
        self.addCleanup(p.db.close)
        p.change(step=-1)
        self.assertEqual(p.head, 3)
        p.change(step=1)
        self.assertEqual(p.head, 4)

    def test_gui(self):
        self.submit()
        from app.ui import Window, QApplication

        app = QApplication.instance() or QApplication([])
        w = Window()
        p = Project(self.path)
        self.addCleanup(p.db.close)
        self.addCleanup(w.close)
        w.select(p)
        w.nav.setCurrentRow(w.nav.count() - 1)
        self.assertEqual(w.discoveries.table.rowCount(), 1)
        from PySide6.QtCore import QTimer
        from PySide6.QtWidgets import QCheckBox, QLineEdit, QPushButton

        def confirm():
            d = app.activeModalWidget()
            if field := d.findChild(QLineEdit, "verification"):
                field.setText("Checked register and identity")
            d.findChild(QCheckBox).click()
            d.findChild(QPushButton, "main").click()

        view = w.discoveries
        view.table.setCurrentCell(0, 0)
        for action in ("accept", "import"):
            self.assertTrue(view.buttons[action].isEnabled())
            QTimer.singleShot(100, confirm)
            view.buttons[action].click()
        with Core(self.path) as c:
            self.assertEqual(len(c.relatives("@B@", "parent", 2)), 2)
            self.assertEqual(c.audit()[-1]["origin"], "GUI")
            self.assertEqual(c.project()["revision"], 4)
            self.assertEqual(c.discoveries()[0]["external"]["provider"], "fixture")
            self.assertIn("_KEEP custom", p.s)

    def test_rollback(self):
        from unittest.mock import patch

        with Core(self.path, ALL) as c:
            plan = c.prepare("update", id="@A@", tag="NAME", value="Test /Smith/")
            token = c.approve(plan, resolve=True)
            with patch("app.expansion.differences", side_effect=ValueError):
                self.assertRaises(ValueError, c.apply, token)
            self.assertTrue(c.integrity())
            self.assertEqual(c.project()["revision"], 1)
            self.assertFalse(c.audit())

    def test_sources(self):
        with Core(self.path, ALL) as c:
            for kind, args in [
                ("source", dict(fields={"TITL": "Register"})),
                (
                    "citation",
                    dict(source="@S@", address="@A@/DEAT:1", fields={"PAGE": "17"}),
                ),
            ]:
                plan = c.prepare(kind, **args)
                c.apply(c.approve(plan, resolve=True))
            self.assertEqual(len(c.citations("@S@")), 1)
            self.assertRaises(ValueError, c.prepare, "father", id="@A@", people=["@B@"])

    def test_stale(self):
        with Core(self.path, ALL) as c:
            token = c.approve(
                c.prepare("person", people=[dict(first="Rae", last="Doe")]),
                resolve=True,
            )
            self.submit()
            self.assertRaises(ValueError, c.apply, token)

    def test_new(self):
        with Core(self.path.with_name("new.gcs"), ALL, name="New") as c:
            self.assertRaises(ValueError, c.get, "@A@")
            plan = c.prepare("person", people=[dict(first="Rae", last="Doe")])
            c.apply(c.approve(plan, resolve=True))
            self.assertEqual(len(c.search()), 1)

    def test_confidence(self):
        with Core(self.path, ALL) as c:
            e = Evidence(
                "Register",
                "p.3",
                "John",
                "Original historical record",
                "2026",
                origin="ai",
                status="accessed",
            )
            c.submit(
                Submission(
                    "@A@",
                    "Father",
                    "fixture",
                    "2026",
                    e,
                    dict(kind="father", value="John", quote="John", identity="Example"),
                    confidence=1,
                )
            )
            self.assertRaises(ValueError, c.review, 0, 2, "Accepted", "Check")
            self.assertEqual(c.history()[0]["objective"], "Father")
            c.review(0, 2, "Rejected")
            c.delete_results([0], 3)
            self.assertFalse(c.discoveries())

    def test_headless(self):
        import subprocess

        cmd = "import sys; sys.path.insert(0,'tests'); import test_api; t=test_api.API(); t.setUp(); t.test_import(); t.doCleanups(); assert 'PySide6' not in sys.modules"
        subprocess.run([sys.executable, "-c", cmd], check=True)

    def test_read_only(self):
        from app.api import DEFAULT, error

        with Core(self.path, DEFAULT - {"submit"}) as c:
            with self.assertRaises(PermissionError) as denied:
                c.submit(None)
            self.assertEqual(error(denied.exception)["code"], "core.denied")
            json.dumps(c.get("@A@"))
            self.assertEqual(c.project()["revision"], 1)

    def test_relationship(self):
        with Core(self.path, ALL) as c:
            preview = c.prepare(
                "father",
                id="@A@",
                people=[dict(first="Jan", last="Hart")],
                ped="ADOPTED",
            )
            c.apply(c.approve(preview, resolve=True))
            self.assertEqual(len(c.relatives("@B@", "parent", 2)), 2)
            self.assertIn("ADOPTED", json.dumps(c.structured()))
            self.assertEqual(
                c.validate_import(self.path.with_suffix(".ged"))["records"], 6
            )
