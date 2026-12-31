import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PySide6.QtWidgets import QApplication
from app.ui import Window, Project
from app.archive import save_document, document_path, update
from app.gui_checks import exercise

app = QApplication.instance() or QApplication([])


class Saving(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve(strict=True)
        self.w = Window()
        self.w.show()
        self.original = self.root / "sample.gcs"
        self.w.select(Project(self.original, self.w.examplePath()))
        self.addCleanup(self.w.close)
        self.addCleanup(lambda: self.w.p.db.close())

    def test_gui(self):
        exercise(self.w, self.root)

    def test_reopen_history(self):
        p = self.w.p
        image = self.root / "sample.png"
        image.write_bytes(b"sample")
        p.change("Review", marks={"review": "accepted"})
        update(p, "tasks", "", {"title": "Check", "status": 0, "priority": 1}, "Trial")
        key = save_document(p, "", {"title": "Test"}, image, True)
        doc = document_path(p, p.research["documents"][key])
        p.change(step=-1)
        history = p.history()
        p.save()
        self.assertEqual(p.history(), history)
        dest = self.root / "other.gcs"
        self.w.select(p.save_as(dest))
        doc.unlink()
        self.w.select(Project(dest))
        copy = self.w.p
        self.assertEqual(copy.history(), history)
        self.assertTrue(copy.research["tasks"])
        self.assertEqual(copy.marks["review"], "accepted")
        copy.change(step=1)
        self.assertEqual(document_path(copy, copy.research["documents"][key]).read_bytes(), b"sample")
        with self.assertRaises(FileExistsError):
            copy.save_as(self.original)
        with self.assertRaises(ValueError):
            copy.save_as(Path(copy.source))

    def test_missing_media(self):
        p = self.w.p
        image = self.root / "sample.png"
        image.write_bytes(b"sample")
        key = save_document(p, "", {"title": "Test"}, image, True)
        document_path(p, p.research["documents"][key]).unlink()
        dest = self.root / "missing.gcs"
        with self.assertRaises(FileNotFoundError):
            p.save_as(dest)
        self.assertFalse(dest.exists())
        p.save()

    def test_shortcuts_and_restart(self):
        import subprocess
        import sys
        from PySide6.QtTest import QTest
        from PySide6.QtCore import Qt
        from app.gui_checks import drive

        self.w.activateWindow()
        QTest.qWait(180)
        app.processEvents()
        self.w.statusBar().clearMessage()
        QTest.keyClick(self.w, Qt.Key_S, Qt.ControlModifier)
        QTest.qWait(180)
        self.assertIn(self.original.name, self.w.statusBar().currentMessage())
        destination = self.root / "restart.gcs"
        self.w.p.change("Check", marks={"review": "restart"})
        flag = Qt.ApplicationAttribute.AA_DontUseNativeDialogs
        old = app.testAttribute(flag)
        try:
            app.setAttribute(flag, True)
            def shortcut():
                QTest.keyClick(self.w, Qt.Key_S, Qt.ControlModifier | Qt.ShiftModifier)
                QTest.qWait(250)
            drive(shortcut, destination)
        finally:
            app.setAttribute(flag, old)
        self.assertEqual(self.w.p.path, destination)
        self.w.p.db.close()
        subprocess.run([sys.executable, "-B", "-c", """
from app.ui import QApplication, Project, Window
import sys
app = QApplication([])
w = Window()
w.select(Project(sys.argv[1]))
w.show()
app.processEvents()
assert w.p.marks["review"] == "restart"
w.p.save()
w.p.db.close()
w.close()
""", str(destination)], check=True, cwd=Path(__file__).resolve().parents[1], timeout=30)


