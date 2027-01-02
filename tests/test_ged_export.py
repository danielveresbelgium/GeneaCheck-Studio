from concurrent.futures import CancelledError
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app.project import Project
from app.work_progress import observer


class FullExport(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve(strict=True)
        self.dest = self.root / "output.ged"
        self.src = self.root / "input.ged"
        self.raw = Path("examples/welcome.ged").read_bytes()
        self.src.write_bytes(self.raw)
        self.p = Project(self.root / "test.gcs", self.src)
        self.addCleanup(self.p.db.close)
        self.before = self.p.path.read_bytes()

    def clean(self):
        self.assertEqual(set(self.root.iterdir()), {self.src, self.p.path})
        self.assertEqual(self.p.path.read_bytes(), self.before)
        self.assertEqual(self.src.read_bytes(), self.raw)

    def test_interruption(self):
        stages = []
        def monitor(*args):
            stages.append(args)
        token = observer.set(monitor)
        try:
            self.p.export(self.dest)
        finally:
            observer.reset(token)
        self.assertEqual(self.dest.read_bytes(), self.raw)
        self.dest.unlink()
        for index in range(len(stages)):
            calls = []
            def stop(*args):
                if len(calls) == index:
                    raise CancelledError()
                calls.append(args)
            token = observer.set(stop)
            try:
                with self.assertRaises(CancelledError):
                    self.p.export(self.dest)
            finally:
                observer.reset(token)
            self.clean()

    def test_failure_and_retry(self):
        with patch("app.ged_export.os.fsync", side_effect=OSError(28, "disk full")):
            with self.assertRaises(OSError):
                self.p.export(self.dest)
        self.clean()
        def race(job):
            result = job()
            self.dest.write_bytes(b"other")
            return result
        with self.assertRaises(FileExistsError):
            self.p.export(self.dest, calculate=race)
        self.assertEqual(self.dest.read_bytes(), b"other")
        self.dest.unlink()
        self.clean()
        def stale(job):
            result = job()
            self.p.head += 1
            return result
        with self.assertRaises(ValueError):
            self.p.export(self.dest, calculate=stale)
        self.p.head -= 1
        self.clean()
        self.p.export(self.dest)
        self.assertEqual(self.dest.read_bytes(), self.raw)

    def test_direct(self):
        from app.ui import Window, QApplication
        from app.export_ui import ExportDialog, QMessageBox, QFileDialog
        app = QApplication.instance() or QApplication([])
        window = Window()
        self.addCleanup(window.close)
        window.select(self.p)
        dialog = ExportDialog(window)
        dialog.kind.setCurrentIndex(dialog.kind.findData("data"))
        dialog.fmt.setCurrentText("GED")
        self.assertTrue(dialog.tabs.isHidden())
        self.assertTrue(dialog.writeButton.isEnabled())
        dialog.fmt.setCurrentText("JSON")
        self.assertFalse(dialog.writeButton.isEnabled())
        dialog.fmt.setCurrentText("GED")
        with (patch.object(QMessageBox, "question", side_effect=[QMessageBox.No, QMessageBox.Yes]) as ask,
              patch.object(QFileDialog, "getSaveFileName", return_value=(str(self.dest), "")),
              patch.object(QMessageBox, "warning") as warn,
              patch.object(QMessageBox, "information")):
            dialog.write()
            self.assertEqual(ask.call_args.args[-1], QMessageBox.No)
            self.clean()
            dialog.write()
            warn.assert_not_called()
        self.assertEqual(self.dest.read_bytes(), self.raw)
        app.processEvents()
