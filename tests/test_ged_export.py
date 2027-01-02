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

    def test_external_revision_and_changed_destination(self):
        from app.local_files import UnsafePath

        from app.local_files import local
        published = False

        def redirected(job):
            nonlocal published
            identity = job()
            published = True
            return identity

        def recheck(path):
            if published and path == self.dest:
                raise UnsafePath()
            return local(path)

        with patch("app.local_files.local", side_effect=recheck):
            with self.assertRaises(UnsafePath):
                self.p.export(self.dest, calculate=redirected)
        self.clean()

        def external(job):
            identity = job()
            other = Project(self.p.path)
            try:
                other.change("other session", marks={"test": True})
            finally:
                other.db.close()
            return identity

        with self.assertRaises(ValueError):
            self.p.export(self.dest, calculate=external)
        self.assertFalse(self.dest.exists())
        self.assertEqual(self.src.read_bytes(), self.raw)

    def test_complete_copy_is_unfiltered(self):
        from app import privacy
        fixture = """0 HEAD
1 GEDC
2 VERS 5.5.1
1 CHAR UTF-8
0 @I1@ INDI
1 NAME Synthetic /Example/
1 BIRT
2 DATE ABT 2020
1 RESN confidential
1 ADDR PrivateMarker
1 NOTE @N@
1 SOUR @S@
1 FAMS @F@
1 FAMS @G@
1 _CUSTOM Marker
0 @I2@ INDI
1 FAMC @F@
1 FAMC @G@
1 SOUR @S@
0 @I3@ INDI
1 FAMS @G@
0 @I4@ INDI
1 NOTE @MISSING@
0 @F@ FAM
1 HUSB @I1@
1 CHIL @I2@
0 @G@ FAM
1 HUSB @I1@
1 WIFE @I3@
1 CHIL @I2@
0 @S@ SOUR
1 TITL SharedMarker
0 @N@ NOTE NoteMarker
0 @M@ OBJE
1 FILE https://example.invalid/private.jpg
0 TRLR
"""
        source = self.root / "privacy.ged"
        source.write_bytes(fixture.encode())
        self.p = Project(self.root / "privacy.gcs", source)
        self.addCleanup(self.p.db.close)
        snapshot = self.p.path.read_bytes()
        for mode in privacy.MODES:
            with patch.object(privacy, "load", return_value=privacy.Policy(mode)), \
                    patch("app.local_files.linked", side_effect=AssertionError("media access")):
                target = self.root / (mode + ".ged")
                self.p.export(target)
                self.assertEqual(target.read_bytes(), fixture.encode())
                self.assertEqual(self.p.path.read_bytes(), snapshot)
