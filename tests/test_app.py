from app.ui import *
from app.check import span, check
from tempfile import TemporaryDirectory
import unittest

app = QApplication([])


class Tests(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.d = Path(d.name)

    def project(self, f="family"):
        p = Project(self.d / (f + ".gcs"), Path("examples", f + ".ged"))
        self.addCleanup(p.db.close)
        return p

    def test_roundtrip(self):
        for f in ("family", "legacy", "seven", "errors"):
            p = self.project(f)
            dest = self.d / (f + ".ged")
            p.export(dest)
            self.assertEqual(
                dest.read_bytes(), Path("examples", f + ".ged").read_bytes()
            )
            if f != "errors":
                self.assertFalse(p.results, p.results)
            with self.assertRaises(FileExistsError):
                p.export(dest)
            with self.assertRaises(ValueError):
                p.export(p.source)

    def test_errors(self):
        p = self.project("errors")
        for word in (
            "cycle",
            "Duplicate ID",
            "Invalid",
            "Born after",
            "Marriage before",
            "Possible duplicate",
            "Structure",
            "No citation",
            "calendar",
            "Conflicting roles",
        ):
            self.assertTrue(any(word in r[2] for r in p.results), word)
        for ext in [".csv", ".json", ".md"]:
            p.export(self.d / ("report" + ext))

    def test_dates(self):
        self.assertIsNone(span("29 FEB 1900"))
        self.assertIsNone(span("JULIAN 1700"))
        self.assertEqual(span("ABT 1900")[0].year, 1897)
        self.assertTrue(span("BEF 1800")[2])
        p = self.project()
        p.change("test", settings=p.settings | {list(limits)[4]: 10})
        self.assertIn("Birth after", str(p.results))

    def test_history(self):
        p = self.project()
        orig = p.s
        p.change("edit", orig.replace("1839", "1739"))
        self.assertTrue(p.results)
        p.change("review", marks={p.results[0][-1]: 2})
        p.change(step=-1)
        self.assertFalse(p.marks)
        p.change(step=-1)
        self.assertEqual(orig, p.s)
        p.change(step=1)
        p.change(step=1)
        self.assertTrue(p.marks)
        self.assertEqual(len(list(self.d.glob("*.bak"))), 0)
        p.export(self.d / "out.ged")
        self.assertEqual(
            (self.d / "out.ged").read_bytes(),
            Path(p.source).read_bytes().replace(b"1839", b"1739"),
        )

    def test_gui(self):
        p = self.project("errors")
        w = Window()
        w.select(p)
        w.show()
        app.processEvents()
        for i in [1, 2, 3, 5, 0, 4]:
            w.nav.setCurrentRow(i)
            app.processEvents()
        w.table.selectRow(0)
        w.review.setCurrentIndex(1)
        w.mark()
        self.assertTrue(p.marks)
        from PySide6.QtCore import QTimer

        w.table.selectRow(0)
        QTimer.singleShot(20, lambda: app.activeModalWidget().reject())
        w.edit()
        ed = Editor(w, 3)
        ed.tag.setCurrentText("OCCU")
        ed.value.setEditText("Boer")
        ed.add()
        ed.save()
        self.assertEqual(p.rs[3].get("OCCU"), "Boer")
        w.language()
        w.theme()
        w.language()
        w.theme()
        w.close()

    def test_conversion(self):
        p = self.project()
        with self.assertRaises(ValueError):
            p.change("version", p.s.replace("5.5.1", "7.0"))
        self.assertEqual(p.head, 1)

    def test_multiple_families(self):
        p = self.project()
        more = p.s.replace("1 FAMS @F@", "1 FAMS @F@\n1 FAMS @B@", 1).replace(
            "0 TRLR", "0 @B@ FAM\n1 HUSB @I1@\n1 SOUR @S@\n0 TRLR"
        )
        p.change("family", more)
        self.assertFalse(p.results, p.results)
        p.change("cycle", more.replace("1 CHIL @I3@", "1 CHIL @I3@\n1 CHIL @I2@"))
        self.assertIn("cycle", str(p.results))

    def test_encoding(self):
        for codec in ("utf-16", "utf-8-sig"):
            data = "0 HEAD\r\n1 GEDC\n2 VERS 7.0\r0 TRLR".encode(codec)
            src = self.d / codec
            src.write_bytes(data)
            p = Project(self.d / (codec + ".gcs"), src)
            self.addCleanup(p.db.close)
            dest = src.with_suffix(".ged")
            p.export(dest)
            self.assertEqual(data, dest.read_bytes())
