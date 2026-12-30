"""Qt controls for #3. All writes stay in temporary projects."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PySide6.QtCore import QSettings, QTimer, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QMessageBox, QMenu

from app import backups, i18n, widgets
from app.branch_ui import BranchDialog
from app.project import Project
from app.ui import Window, history_label
from app.widgets import t
from test_branch import GED

app = QApplication.instance() or QApplication([])


class BranchUI(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        ged = Path(tmp.name) / "synthetic.ged"
        ged.write_text(GED, encoding="utf8", newline="")
        self.p = Project(ged.with_suffix(".gcs"), ged)
        self.addCleanup(self.p.db.close)
        self.addCleanup(i18n.select, i18n.current)
        self.addCleanup(setattr, widgets, "nl", widgets.nl)
        cfg = QSettings(str(ged.with_suffix(".ini")), QSettings.IniFormat)
        scheduled = patch("app.management.scheduled")
        scheduled.start()
        self.addCleanup(scheduled.stop)
        with patch("app.ui.QSettings", return_value=cfg):
            self.w = Window()
        self.addCleanup(self.w.close)
        self.w.select(self.p)
        self.w.nav.setCurrentRow(8)
        self.w.show()
        app.processEvents()

    def dialog(self):
        dialog = BranchDialog(self.w, "@R@")
        dialog.show()
        app.processEvents()
        self.addCleanup(dialog.close)
        return dialog

    def respond(self, dialog, delete=False):
        result = []

        def answer():
            prompt = app.activeModalWidget()
            if isinstance(prompt, QMessageBox):
                result.append(prompt.defaultButton().text())
                if delete:
                    next(b for b in prompt.buttons()
                         if prompt.buttonRole(b) == QMessageBox.DestructiveRole).click()
                else:
                    QTest.keyClick(prompt, Qt.Key_Return)

        QTimer.singleShot(0, answer)
        dialog.review.click()
        self.assertEqual(result, [t("assistant.cancel")])

    def test_options_and_cancel(self):
        d = self.dialog()
        self.assertFalse(d.include_root.isChecked() or d.partners.isChecked())
        self.assertTrue(d.cancel.isDefault())
        self.assertEqual(d.plan.people, ("@A@", "@B@", "@C@"))
        self.assertIn("@P@", d.tabs.widget(1).toPlainText())
        self.assertIn("CHIL", d.tabs.widget(2).toPlainText())
        d.include_root.click()
        self.assertIn("@R@", d.plan.people)
        d.partners.click()
        self.assertIn("@P@", d.plan.people)
        self.respond(d)
        self.assertTrue(d.isVisible())
        d.cancel.click()
        self.assertEqual(self.p.head, 1)
        self.assertFalse(backups.folder(self.p.path).exists())

    def test_actions_and_history(self):
        seen = []

        def choose():
            menu = app.activePopupWidget()
            if isinstance(menu, QMenu):
                action = next((a for a in menu.actions() if a.text() == t("branch.title") + "…"), None)
                if action is None:
                    menu.close()
                    return
                menu.setActiveAction(action)
                QTimer.singleShot(0, review)
                QTest.keyClick(menu, Qt.Key_Return)

        def review():
            d = app.activeModalWidget()
            if isinstance(d, BranchDialog):
                seen.append(d.root)
                self.respond(d, True)
                if d.isVisible():
                    d.reject()

        QTimer.singleShot(0, choose)
        self.w.graph.actions_button.click()
        self.assertEqual(seen, ["@R@"])
        self.assertIsNone(self.w.tree.find("@A@"))
        self.assertEqual(len(list(backups.entries(self.p.path))), 1)
        self.w.step(-1)
        self.assertEqual(self.p.s, GED)
        self.assertIsNotNone(self.w.tree.find("@A@"))
        self.w.step(1)
        self.assertIsNone(self.w.tree.find("@A@"))

    def test_stale(self):
        d = self.dialog()
        self.p.change("revision", marks={"test": 1})
        self.respond(d, True)
        self.assertFalse(d.review.isEnabled())
        self.assertIn(t("branch.stale"), d.tabs.widget(0).toPlainText())
        self.assertEqual(self.p.s, GED)

    def test_backup_failure(self):
        d = self.dialog()
        with patch("app.backups.create", side_effect=OSError("disk full")):
            self.respond(d, True)
        self.assertIn("disk full", d.tabs.widget(0).toPlainText())
        self.assertIsNone(d.plan)
        self.assertEqual(self.p.head, 1)

    def test_cycle(self):
        self.p.change("cycle", GED.replace("1 FAMS @H@", "1 FAMS @H@\n1 FAMC @G@")
                      .replace("1 CHIL @C@", "1 CHIL @C@\n1 CHIL @R@"))
        d = self.dialog()
        self.assertFalse(d.review.isEnabled())
        self.assertIn(t("branch.cycle"), d.tabs.widget(0).toPlainText())
        self.assertIn("@R@", d.tabs.widget(0).toPlainText())

    def test_shared_branch_and_boundary(self):
        text = GED.replace("1 FAMC @F@", "1 FAMC @F@\n1 FAMC @X@").replace(
            "0 @U@ INDI", "0 @X@ FAM\n1 HUSB @U@\n1 CHIL @A@\n0 @U@ INDI\n1 FAMS @X@")
        self.p.change("shared", text)
        d = self.dialog()
        d.include_root.click()
        d.partners.click()
        kept = d.tabs.widget(1).toPlainText()
        self.assertIn(t("branch.protected"), kept)
        self.assertIn("@X@", kept)
        self.assertIn("@C@", kept)
        self.assertNotIn("@C@", d.tabs.widget(0).toPlainText())
        self.assertIn("@X@", d.tabs.widget(2).toPlainText())

    def test_empty_plan(self):
        d = BranchDialog(self.w, "@U@")
        self.addCleanup(d.close)
        self.assertFalse(d.review.isEnabled())
        self.assertIn(t("branch.empty"), d.summary.text())

    def test_languages_and_themes(self):
        for code, title in (("en", "Delete family branch"), ("nl", "Familietak verwijderen")):
            for dark in (True, False):
                widgets.nl = i18n.select(code)
                self.w.dark = dark
                self.w.build(8)
                d = self.dialog()
                self.assertEqual(d.windowTitle(), title)
                self.assertEqual(history_label("Delete family branch"), title)
                self.assertEqual(d.tabs.count(), 3)
                self.assertNotIn("branch.", d.summary.text())
                self.assertGreaterEqual(d.review.width(), d.review.sizeHint().width())
                self.assertFalse(d.grab().isNull())
                d.close()
