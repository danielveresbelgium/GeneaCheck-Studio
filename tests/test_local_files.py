"""Synthetic only. Intercept every simulated network lookup before Windows."""
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace as NS
from unittest import TestCase
from unittest.mock import Mock, patch

from PySide6.QtWidgets import QApplication, QWidget, QMessageBox
from app import local_files as files, archive, viewer, backups
from app.library import Library
from app.project import Project
from app.tree import Tree
from app.report import Publication, Options

REMOTE = r"\\fixture.invalid\share\sample.png"


class Policy(TestCase):
    def test_external_spellings(self):
        with patch.object(files, "_attributes", side_effect=AssertionError), \
                patch.object(files, "_device", side_effect=AssertionError):
            for value in (REMOTE, REMOTE.replace("\\", "/"), r"\\?\UNC\fixture.invalid\share\x.txt",
                          r"\\.\C:\x.txt", r"\??\UNC\fixture.invalid\share\x.txt",
                          r"\\?\GLOBALROOT\Device\Mup\x.txt", r"\\fixture.invalid\pipe\x.txt",
                          "https://fixture.invalid/x.txt", "file://fixture.invalid/x.txt",
                          "file:x.txt", "C:x.txt", r"\x.txt", "CON.txt", "../x.txt", "x.txt:stream"):
                with self.subTest(value=value), self.assertRaises(files.UnsafePath):
                    files.local(value)
                if value not in (REMOTE, REMOTE.replace("\\", "/")):
                    with self.assertRaises(files.UnsafePath):
                        files.linked(value, Mock(side_effect=AssertionError))

    def test_mapping(self):
        drive = r"Z:\doc.txt"
        with patch.object(files, "_device", return_value=r"\Device\Mup\mock") as device, \
                patch.object(files, "_attributes", side_effect=AssertionError):
            self.assertFalse(files.local_file(drive))
            self.assertEqual(files.linked(drive, lambda _: True), Path(drive))
            device.side_effect = [r"\Device\Mup\mock", r"\Device\Mup\changed"]
            with self.assertRaises(files.UnsafePath):
                files.linked(drive, lambda _: True)
            device.side_effect = None
            device.return_value = r"\??\UNC\fixture.invalid\share"
            with self.assertRaises(files.UnsafePath):
                files.linked(drive, Mock(side_effect=AssertionError))

    def test_redirected_parent_and_companion(self):
        with patch.object(files, "_device", return_value=r"\Device\HarddiskVolume1"), \
                patch.object(files, "_attributes", side_effect=[16, 0x410]) as attributes:
            with self.assertRaises(files.UnsafePath):
                files.linked(r"C:\link\x.txt", Mock(side_effect=AssertionError))
            self.assertEqual(attributes.call_count, 2)
            for ext in ("-wal", "-journal", "-shm"):
                attributes.side_effect = lambda path: 0x400 if path.name.endswith(ext) else 0
                with self.assertRaises(files.UnsafePath):
                    files.project_file(r"C:\example.gcs")
            attributes.side_effect = lambda path: 0x400 if path.name.endswith(".backups") else 0
            with self.assertRaises(files.UnsafePath):
                backups.listing(Path(r"C:\example.gcs"))

    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        g = Path(tmp.name) / "fiction.ged"
        g.write_text("0 HEAD\n1 GEDC\n2 VERS 7.0\n0 @A@ INDI\n1 NAME Ada /Example/\n"
                     "1 DEAT Y\n1 OBJE\n2 FILE " + REMOTE + "\n2 FILE sample.jpg\n0 TRLR\n")
        self.p = Project(g.with_suffix(".gcs"), g)
        self.addCleanup(self.p.db.close)
        self.item = dict(path=REMOTE, managed=False, title="Sample", sha="a"*64)
        self.p.marks["_research"] = self.data = {"documents": {"x": self.item}}

    def test_automatic_routes(self):
        p = self.p
        p.source = r"\\fixture.invalid\share\origin.ged"
        tree = Tree(p)
        ui = NS(mode="documents", p=p, data=self.data, search=NS(text=lambda: ""),
                filter=NS(currentIndex=lambda: 0, itemText=str), fill=Mock(), table=None, info=Mock())
        with patch.object(Path, "is_file", side_effect=AssertionError), \
                patch.object(Path, "resolve", side_effect=AssertionError), \
                patch.object(files, "_attributes", side_effect=AssertionError), \
                patch("app.report.digest", side_effect=AssertionError), \
                patch("app.viewer.confirm_network", side_effect=AssertionError):
            findings = list(archive.research_checks(p, tree, {}))
            self.assertGreaterEqual(sum(f[1] == archive.reference("files.unchecked")
                                        for f in findings), 3)
            Library.populate(ui)
            ui.fill.assert_called_once()
            pub = Publication(p, Options(kind="documents", contacts=True, notes=True, private=True,
                              documents=True, photos=True, years=False, living="include"))
            self.assertEqual(pub.docs[0][-1], "")
            self.assertTrue(pub.warning)
            with self.assertRaises(files.UnsafePath):
                Project(REMOTE)
            with patch.object(files, "project_file", return_value=p.path), \
                    self.assertRaises(files.UnsafePath):
                Project(p.path, p.source)

    def test_prompt_and_viewer(self):
        app = QApplication.instance() or QApplication([])
        parent = QWidget()
        self.item["path"] = REMOTE[:-3] + "txt"
        with patch.object(files, "_attributes", side_effect=AssertionError), \
                patch.object(viewer, "_read_text", return_value="fixture") as reader, \
                patch.object(QMessageBox, "exec", return_value=QMessageBox.No):
            with self.assertRaises(files.UnsafePath):
                viewer.Viewer(parent, self.p, "x")
            reader.assert_not_called()
            with patch.object(viewer, "confirm_network", side_effect=[True, False]) as ask:
                dialog = viewer.Viewer(parent, self.p, "x")
                dialog.close()
                with self.assertRaises(files.UnsafePath):
                    viewer.Viewer(parent, self.p, "x")
                self.assertEqual(ask.call_count, 2)
                reader.assert_called_once_with(Path(self.item["path"]))
            self.assertEqual(archive.document_status(self.p, self.item), 4)

    def test_reopen(self):
        p = self.p
        p.db.execute("update meta set source=?", (REMOTE,))
        import json
        p.db.execute("update revisions set marks=?", (json.dumps(p.marks),))
        p.db.commit()
        original = files._attributes

        def guarded(path):
            self.assertEqual(path.drive, p.path.drive)
            return original(path)

        with patch.object(files, "_attributes", guarded), patch.object(Path, "resolve", side_effect=AssertionError):
            reopened = Project(p.path)
            self.addCleanup(reopened.db.close)
            self.assertEqual(reopened.source, REMOTE)
            self.assertEqual(archive.document_status(reopened, reopened.research["documents"]["x"]), 4)

    def test_local_junction(self):
        import _winapi
        base = self.p.path.parent
        source = base / "real"
        source.mkdir()
        (source / "doc.txt").write_text("fiction")
        link = base / "redirect"
        _winapi.CreateJunction(str(source), str(link))
        self.addCleanup(link.rmdir)
        self.assertTrue(link.is_junction())
        with self.assertRaises(files.UnsafePath):
            viewer.text_file(link / "doc.txt")
        self.assertTrue(files.local_file(source / "doc.txt"))

    def test_disguised_image(self):
        image = self.p.path.parent / "wrong.png"
        image.write_bytes(b'<svg xmlns="http://www.w3.org/2000/svg" width="1" height="1"/>')
        self.assertTrue(viewer._raster(image).isNull())

    def test_local_and_managed(self):
        p = self.p
        folder = p.path.with_name(p.path.name + ".documents")
        folder.mkdir()
        file = folder / "test.txt"
        file.write_text("fiction")
        self.item.update(path=str(file))
        self.assertEqual(archive.document_status(p, self.item), 2)
        self.assertEqual(viewer.text_file(file), "fiction")
        self.assertEqual(archive.media_path(p, "image.jpg"), p.path.parent / "image.jpg")
        p.source = str(folder / "sub.ged")
        self.assertEqual(archive.media_path(p, "../image.jpg"), p.path.parent / "image.jpg")
        with self.assertRaises(files.UnsafePath):
            archive.media_path(p, "../image.jpg", relative_only=True)
        self.item.update(path=str(file.relative_to(p.path.parent)), managed=True)
        self.assertEqual(archive.document_status(p, self.item), 1)
        for value in ("../test.txt", REMOTE, "wrong/test.txt"):
            self.item.update(path=value)
            with self.assertRaises(ValueError):
                archive.document_path(p, self.item, confirm=Mock(side_effect=AssertionError))
