from datetime import datetime, timedelta
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app import backups, i18n, widgets
from app.archive import document_path, save_document
from app.expansion import propose
from app.presentation import describe, title
from app.project import Project
from app.tree import Tree
from app.ui import Window

app = widgets.QApplication.instance() or widgets.QApplication([])


class Management(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "sample.gcs"
        self.p = Project.new(self.path, "Sample", "Zoë", "Family")
        self.addCleanup(self.p.db.close)

    def test_build(self):
        p = self.p
        self.assertEqual(p.results, [])
        self.assertFalse(Tree(p).kind("INDI"))
        with self.assertRaises(FileExistsError):
            Project.new(p.path, "Other")
        tree, root = propose(
            p, "", people=[dict(first="Ada", last="Example", BIRT="1890")]
        )
        p.change("Add", tree.text())
        tree, child = propose(
            p, "child", root, people=[dict(first="Jo", last="Example", BIRT="1912")]
        )
        p.change("Child", tree.text())
        p.save()
        copy = p.save_as(self.root / "copy.gcs")
        self.addCleanup(copy.db.close)
        self.assertEqual(copy.marks["_project"]["author"], "Zoë")
        self.assertEqual(Tree(copy).kind("FAM")[0].val("CHIL"), child)
        copy.export(self.root / "tree.ged")
        reopened = Project(self.root / "import.gcs", self.root / "tree.ged")
        self.addCleanup(reopened.db.close)
        self.assertEqual(reopened.s, p.s)

    def test_edit_session(self):
        p = self.p
        tree, root = propose(
            p, "", people=[dict(first="Ada", last="Sample", BIRT="1860")]
        )
        p.change("Add", tree.text())
        for i in range(25):
            tree, who = propose(
                p, "child", root, people=[dict(first=f"Child{i}", last="Sample")]
            )
            p.change("Child", tree.text())
            for tag, text in [
                ("OCCU", "Printer"),
                ("NOTE", f"Register {i}"),
                ("RESI", f"Town {i}"),
            ]:
                tree = Tree(p)
                tree.find(who).add(tag, text)
                p.change(tag, tree.text())
            p.save()
        self.assertEqual(p.head, 102)
        last = p.s
        p.change(step=-1)
        self.assertNotEqual(p.s, last)
        other = Project(p.path)
        self.addCleanup(other.db.close)
        other.change(step=1)
        self.assertEqual(other.s, last)
        self.assertFalse(backups.folder(p.path).exists())
        self.assertFalse(list(self.root.glob("*.bak")))

    def test_protect_rollback(self):
        p = self.p
        with patch.object(backups, "read_options", return_value=("off", 10, True)):
            with self.assertRaises(ZeroDivisionError):
                p.change(
                    "Import", marks={"a": 1}, critical="import", verify=lambda s: 1 / 0
                )
        p.save()
        self.assertEqual(len(backups.listing(p.path)), 1)
        self.assertEqual(p.head, 1)
        with patch.object(backups, "read_options", return_value=("off", 10, False)):
            p.change("review", critical="batch")
            p.change("upgrade", critical="migration")
        self.assertEqual(len(backups.listing(p.path)), 2)
        with patch.object(backups, "create", side_effect=OSError("disk full")):
            with self.assertRaises(OSError):
                p.change("upgrade", critical="migration")
        p.save()
        self.assertEqual(p.head, 3)

    def test_schedule(self):
        path = self.path
        now = datetime(2026, 1, 7, 10)
        self.assertTrue(backups.due(path, "daily", now, now))
        self.assertFalse(backups.due(path, "off", now, now))
        backups.create(path, "scheduled", "daily", now=now)
        for freq in ("daily", "weekly", "session"):
            self.assertFalse(backups.due(path, freq, now, now + timedelta(hours=1)))
        later = now + timedelta(days=1)
        self.assertTrue(backups.due(path, "daily", now, later))
        self.assertFalse(backups.due(path, "weekly", now, later))
        self.assertTrue(backups.due(path, "session", later, later))
        self.assertTrue(backups.due(path, "weekly", now, now + timedelta(days=7)))

    def test_retention(self):
        legacy = self.root / "sample.gcs.20240101-120000-000000.bak"
        legacy.write_bytes(b"legacy")
        manual = backups.create(self.path, "manual", "manual")
        protective = backups.create(self.path, "protective", "merge")
        for i in range(7):
            latest = backups.create(self.path, "scheduled", "daily", 5)
        items = dict(backups.listing(self.path))
        self.assertEqual(len(items), 8)
        for path in (legacy, manual, protective, latest):
            self.assertTrue(path in items and path.exists())
        backups.remove(self.path, manual)
        self.assertFalse(manual.exists())

    def test_restore_history(self):
        src = self.root / "note.txt"
        src.write_text("synthetic")
        p = self.p
        key = save_document(p, "", {"title": "Register"}, src, True)
        doc = document_path(p, p.research["documents"][key])
        p.change(step=-1)
        file = backups.create(p.path, "manual", "manual")
        p.change(step=1)
        dest = self.root / "restored.gcs"
        with patch.object(backups, "read_options", return_value=("off", 0, False)):
            backups.restore(p.path, file, dest)
        self.assertEqual(backups.listing(p.path)[0][1]["reason"], "restore")
        copy = Project(dest)
        self.addCleanup(copy.db.close)
        self.assertEqual(copy.head, 1)
        copy.change(step=1)
        media = document_path(copy, copy.research["documents"][key])
        self.assertNotEqual(media, doc)
        self.assertEqual(media.read_bytes(), src.read_bytes())
        doc.unlink()
        self.assertTrue(media.exists())
        file.write_bytes(b"corrupt")
        with self.assertRaises(ValueError):
            backups.restore(p.path, file, self.root / "broken.gcs")
        self.assertFalse((self.root / "broken.gcs").exists())

    def test_reschedule(self):
        start = datetime.now()
        file = backups.schedule(self.path,"daily",start,10)
        self.assertTrue(file.is_file())
        self.assertIsNone(backups.schedule(self.path,"daily",start,10))
        self.assertEqual(len(backups.listing(self.path)),1)

    def test_catalogs(self):
        from validate_translations import unused
        self.assertEqual(unused(),[])
        for code in ("en", "nl"):
            data, errors = i18n.validate(i18n.ROOT / (code + ".json"), i18n.EN)
            self.assertFalse(errors)
            self.assertEqual(set(data), set(i18n.EN))
        self.assertEqual(i18n.translate("backup.count", "nl", 1), "1 back-up")
        self.assertEqual(i18n.translate("backup.count", "nl", 3), "3 back-ups")
        path = self.root / "fr.json"
        path.write_text('{"a":1,"a":2}')
        self.assertIn("duplicate", str(i18n.validate(path, i18n.EN)[1]))
        path.write_text("[")
        self.assertNotIn("fr", i18n.discover(self.root))
        path.write_text("{}")
        self.assertIn("metadata", str(i18n.validate(path, i18n.EN)[1]))
        path.write_text(
            json.dumps(
                {
                    "_meta": {"code": "fr", "name": "Français"},
                    "project.new": "Nouveau projet",
                    "ai.contacting": "{url.__class__}",
                    "bogus": "!",
                }
            )
        )
        with patch.object(i18n, "catalogs", i18n.discover(self.root)):
            self.assertEqual(i18n.translate("project.new", "fr"), "Nouveau projet")
            self.assertEqual(i18n.translate("nav.people", "fr"), "People")
            self.assertEqual(i18n.translate("ai.contacting", "fr"), "Contacting {url}")
        errors = str(i18n.validate(path, i18n.EN)[1])
        for issue in ("missing", "unused", "placeholders"):
            self.assertIn(issue, errors)

    def test_language(self):
        cfg = widgets.QSettings(
            str(self.root / "prefs.ini"), widgets.QSettings.IniFormat
        )
        with (
            patch("app.ui.QSettings", return_value=cfg),
            patch.object(widgets, "nl", False),
            patch.object(i18n, "current", "en"),
        ):
            w = Window()
            self.addCleanup(w.close)
            w.language("nl")
            cfg.sync()
            w2 = Window()
            self.addCleanup(w2.close)
            self.assertEqual(w2.nav.item(3).text().strip(), "Bevindingen")
            p = Project(self.root / "old.gcs", Path("examples/welcome.ged"))
            self.addCleanup(p.db.close)
            item = next(x for x in p.results if x[2].startswith("Parent born"))
            self.assertEqual(title(item), "Ouder geboren na kind")
            self.assertIn("ouder", describe(Tree(p), item)[1].lower())
            w2.language("en")
            self.assertEqual(title(item), "Parent born after child")
            self.assertEqual(
                item, next(x for x in p.results if x[2].startswith("Parent born"))
            )
