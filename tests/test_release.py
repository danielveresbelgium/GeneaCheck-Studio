import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PIL import Image
from PySide6.QtWidgets import QApplication, QDialog
from PySide6.QtGui import QIcon
from PySide6.QtCore import QEvent

from app import widgets
from app.ui import Window, Project, pages

app = QApplication.instance() or QApplication([])


class Release(unittest.TestCase):
    def test_artwork(self):
        with Image.open("assets/geneacheck.ico") as im:
            self.assertEqual(im.ico.sizes(), {(n,n) for n in (16,20,24,32,40,48,64,96,128,256)})
        old = app.windowIcon()
        self.addCleanup(app.setWindowIcon, old)
        app.setWindowIcon(QIcon("assets/geneacheck.ico"))
        window = Window()
        self.addCleanup(window.close)
        for obj in (window, QDialog(window)):
            self.assertFalse(obj.windowIcon().pixmap(32,32).isNull())

    def test_sidebar(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(widgets, "nl", False):
            w = Window()
            p = Project(Path(folder)/"demo.gcs", Path("examples/welcome.ged"))
            try:
                w.select(p)
                w.show()
                for nl in (False, True):
                    widgets.nl = nl
                    for dark in (False, True):
                        w.dark = dark
                        w.build()
                        for size in ((1024, 700), (1440, 900)):
                            w.resize(*size)
                            app.sendPostedEvents(None, QEvent.DeferredDelete)
                            app.processEvents()
                            self.assertEqual([w.nav.item(i).text().strip() for i in range(w.nav.count())
                                              if not w.nav.item(i).isHidden()],
                                             [widgets.t(s) for i,s in enumerate(pages) if i!=7])
                            btn = w.settingsButton
                            self.assertEqual(btn.text().strip(), "Instellingen" if nl else "Settings")
                            self.assertGreater(btn.y(), w.nav.geometry().bottom())
                            self.assertEqual(btn.geometry().bottom(), btn.parentWidget().height()-1)
                            btn.click()
                            self.assertEqual(w.page, 7)
                            self.assertTrue(btn.isChecked())
                            w.nav.setCurrentRow(1)
                            self.assertFalse(btn.isChecked())
                            self.assertEqual(w.page, 1)
            finally:
                w.close()
                p.db.close()
