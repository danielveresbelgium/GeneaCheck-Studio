"""Exercise the local dialog on the synthetic citation fixture."""
import json
import unittest
from unittest.mock import patch
from PySide6.QtWidgets import QApplication, QFileDialog, QMessageBox
from app import i18n
from app.ui import Window
from app.integrity_ui import Integrity, navigate, export
import test_reference_links as fixtures


class IntegrityTests(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.case = fixtures.References("test_editor_delete")
        self.case.setUp()
        self.addCleanup(self.case.doCleanups)
        self.addCleanup(i18n.select, i18n.current)
        self.window = Window()
        self.window.clock.stop()
        self.window.select(self.case.p)
        self.addCleanup(self.window.close)

    def test_empty_cancel_and_failure(self):
        dialog = Integrity(self.window)
        self.assertEqual(dialog.rows, [])
        self.assertFalse(dialog.open_button.isEnabled())
        with patch.object(QFileDialog, "getSaveFileName", return_value=("", "")), patch.object(
                QMessageBox, "warning") as warn:
            dialog.save()
            warn.assert_not_called()
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(self.case.p.path), "")), patch.object(
                QMessageBox, "warning") as warn:
            dialog.save()
            warn.assert_called_once()

    def test_history_navigation_and_export(self):
        p = self.case.p
        p.change("remove", fixtures.GED.replace(fixtures.A, ""))
        before = p.head, p.db.total_changes, p.path.read_bytes()
        for lang in ("nl", "en"):
            i18n.select(lang)
            for dark in (True, False):
                self.window.dark = dark
                self.window.build()
                dialog = Integrity(self.window)
                self.assertIn("Projectintegriteit" if lang == "nl" else "Check project", dialog.windowTitle())
                self.assertEqual(dialog.rows[0]["reason"], "detached_history")
                navigate(self.window, dialog.rows[0])
                self.assertEqual(self.window.library.selected(), self.case.key)
        path = self.case.root / "report.json"
        with patch.object(QFileDialog, "getSaveFileName", return_value=(str(path), "")):
            dialog.save()
        self.assertEqual(json.loads(path.read_text())["findings"], dialog.rows)
        with self.assertRaises(FileExistsError):
            export(path, 0, [])
        self.assertEqual(before, (p.head, p.db.total_changes, p.path.read_bytes()))
