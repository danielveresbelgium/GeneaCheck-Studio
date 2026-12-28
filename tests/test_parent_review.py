import unittest, tempfile
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from PySide6.QtWidgets import (QApplication,QCheckBox,QComboBox,QDialog,QLineEdit,
                                QMessageBox,QPushButton,QVBoxLayout)
from PySide6.QtCore import QTimer
from app import research as r
from app.assistant import workspace
from app.project import Project
from test_research import fixture

app = QApplication.instance() or QApplication([])


class ParentReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        ged = root / 'test.ged'
        ged.write_text("0 HEAD\n1 GEDC\n2 VERS 7.0\n0 @A@ INDI\n1 NAME Thomas /Bennett/\n"
                       "0 @P@ INDI\n1 NAME William /Bennett/\n0 TRLR\n")
        self.p = Project(root / 'test.gcs', ged)
        self.addCleanup(self.p.db.close)
        self.d = QDialog()
        self.v = workspace(SimpleNamespace(p=self.p,refresh=lambda:None),self.d,QVBoxLayout(self.d))
        self.row = fixture(self.p) | dict(status="Pending",verification="")
        self.errors = []

    def show(self):
        r.review(self.p,[self.row])
        self.v.refresh()
        self.v.table.selectRow(0)

    def click(self,key,edit=None):
        def respond():
            d = app.activeModalWidget()
            try:
                if edit:
                    edit(d)
                if box := d.findChild(QCheckBox):
                    box.click()
                d.findChild(QPushButton,"main").click()
            except Exception as exc:
                self.errors.append(exc)
                d.reject()
        b = self.v.buttons[key]
        self.assertTrue(b.isEnabled(),self.v.reason.text())
        if key != "reject":
            QTimer.singleShot(10,respond)
        with patch.object(QMessageBox,"exec",lambda msg:self.errors.append(msg.text())):
            b.click()
        self.assertFalse(self.errors,self.errors)

    def test_existing(self):
        self.row.update(target="@P@",anchor="William /Bennett/")
        self.row["claim"]["date"]="1864"
        self.show()
        self.assertFalse(self.v.buttons["accept"].isEnabled())
        def fix(d):
            c=d.findChild(QComboBox,"reviewChild")
            c.setCurrentIndex(c.findData("@A@"))
            c=d.findChild(QComboBox,"reviewParent")
            c.setCurrentIndex(c.findData("@P@"))
            d.findChild(QLineEdit,"review_date").clear()
        self.click("edit",fix)
        before=self.p.s
        self.click("accept",lambda d:d.findChild(QLineEdit,"verification").setText("Whitby and occupation"))
        self.assertEqual(self.p.s,before)
        self.assertEqual(self.p.marks["_discoveries"][0]["status"],"Accepted")
        with patch("app.assistant.confirm",return_value=False):
            self.v.buttons["import"].click()
        self.assertEqual(self.p.s,before)
        self.click("import")
        after=self.p.s
        self.assertEqual(after.count(" INDI"),2)
        self.assertIn("1 HUSB @P@",after)
        self.assertIn("1 CHIL @A@",after)
        self.assertEqual(self.p.marks["_discoveries"][0]["status"],"Imported")
        self.p.change(step=-1)
        self.assertEqual(self.p.s,before)
        self.assertEqual(self.p.marks["_discoveries"][0]["status"],"Accepted")
        self.p.change(step=1)
        self.assertEqual(self.p.s,after)
        self.v.refresh()
        self.row.update(parent_id="@P@")
        self.show()
        self.assertFalse(self.v.buttons["accept"].isEnabled())

    def test_manual(self):
        self.row["evidence"]["method"]="manual_required"
        self.show()
        self.assertFalse(self.v.buttons["accept"].isEnabled())
        self.assertTrue(self.v.reason.text())
        self.click("reject")
        self.assertEqual(self.p.marks["_discoveries"][0]["status"],"Rejected")

    def test_hypothesis(self):
        self.row=fixture(self.p,"hypothesis")
        self.show()
        self.assertFalse(self.v.buttons["import"].isEnabled())
        with self.assertRaises(ValueError):
            r.preview(self.p,[0])

    def test_missing(self):
        self.row["original"]["quote"]=""
        self.show()
        self.assertFalse(self.v.buttons["accept"].isEnabled())
        self.assertTrue(self.v.buttons["edit"].isEnabled())

    def test_self(self):
        self.row.update(target="@P@",anchor="William /Bennett/",parent_id="@P@")
        self.show()
        self.assertFalse(self.v.buttons["accept"].isEnabled())
