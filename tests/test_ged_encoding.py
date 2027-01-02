import codecs
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from app.ansel import NAME
from app.core import decode
from app.ged_encoding import EncodingChoice, imported
from app.merge import Plan
from app.project import Project

HEAD = b"0 HEAD\r\n1 GEDC\r\n2 VERS 5.5.1\r\n"
ANSEL = HEAD + b"1 CHAR ANSEL\r\n"
TAIL = b"\r\n0 TRLR\r\n"


class Legacy(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.root = Path(d.name)
        self.src = self.root / "source.ged"
        self.path = self.root / "project.gcs"
        self.out = self.root / "out.ged"

    def test_reference(self):
        # GEDCOM 5.5.1 Appendix C and GEDCOM 5.3 extensions.
        for raw, text in [(b"\xa1\xe2od\xe2z", "Ło\u0301dz\u0301"),
                          (b"Preu\xcfen", "Preußen"), (b"\xbe\xbf\xfc=", "□■=\u0338"),
                          (b"\xe2\xe8u", "u\u0308\u0301"), (b"\xe8\xe2u", "u\u0301\u0308"),
                          (b"\xc3\xa5\xb5\xa6\xb6", "©ÆæŒœ")]:
            self.assertEqual(raw.decode(NAME), text)
            self.assertEqual(text.encode(NAME), raw)
        self.assertEqual("ǘéë".encode(NAME), b"\xe2\xe8u\xe2e\xe8e")
        for raw in (b"\xe2", b"\xe2\n", b"\xe8\r", b"\xe2 ", b"\xff", b"\xe2\xff"):
            with self.assertRaises(EncodingChoice):
                imported(ANSEL + b"1 NOTE " + raw)
        for text in ("\u0301", "\n\u0301", " \u0301", "😀"):
            with self.assertRaises(UnicodeEncodeError):
                text.encode(NAME)

    def test_aliases_and_bom(self):
        for label in (b"CP1252", b"ANSI", b"WINDOWS-1252"):
            data = HEAD + b"1 CHAR " + label + b"\r\n1 NOTE \xeb\x80\x92" + TAIL
            text, codec, bom = imported(data)
            self.assertIn("ë€’", text)
            self.assertEqual(bom + text.encode(codec), data)
        for bom, codec in [(codecs.BOM_UTF8, "utf8"), (codecs.BOM_UTF16_LE, "utf-16-le"),
                           (codecs.BOM_UTF16_BE, "utf-16-be")]:
            data = bom + "0 HEAD\n1 NOTE Zoë\n0 TRLR".encode(codec)
            self.assertEqual(imported(data)[1:], (codec, bom))
        with self.assertRaises(EncodingChoice):
            imported(codecs.BOM_UTF8 + ANSEL)
        self.assertIn("1 CHAR UTF-8", imported(codecs.BOM_UTF8 + ANSEL, "UTF-8")[0])
        with self.assertRaises(ValueError):
            imported(ANSEL + b"1 CHAR ANSI" + TAIL)
        self.assertEqual(imported(HEAD + b"1 NOTE " + b"a"*9000 + b"\n1 CHAR ANSI\n1 NOTE \xe9")[1], "cp1252")
        self.assertEqual(decode(HEAD + b"0 @I@ INDI\n1 CHAR ANSI" + TAIL)[1], "utf8")

    def test_original(self):
        data = ANSEL + b"1 NOTE \xcd\xce\xe8\xe2u" + TAIL
        self.src.write_bytes(data)
        p = Project(self.path, self.src)
        p.db.close()
        p = Project(self.path)
        self.addCleanup(p.db.close)
        p.export(self.out)
        self.assertEqual(data, self.out.read_bytes())
        with self.assertRaises(ValueError):
            p.change("ambiguous", p.s.replace("eo", "ee"))
        p.change("safe", p.s.replace("0 TRLR", "0 @I@ INDI\r\n0 TRLR"))
        p.export(self.root / "safe.ged")
        self.assertIn(b"\xcd\xce", (self.root / "safe.ged").read_bytes())

    def test_override(self):
        raw = HEAD + b"1 NOTE Jos\xe9" + TAIL
        self.src.write_bytes(raw)
        with self.assertRaises(EncodingChoice):
            Project(self.path, self.src)
        self.assertFalse(self.path.exists())
        with self.assertRaises(ValueError):
            Project(self.path, self.src, encoding="ANSI", expected=b"stale")
        p = Project(self.path, self.src, encoding="WINDOWS-1252", expected=raw)
        p.change("edit", p.s.replace("José", "René"))
        p.db.close()
        p = Project(self.path)
        self.addCleanup(p.db.close)
        self.assertEqual(p.db.execute("select original from meta").fetchone()[0], raw)
        self.assertEqual(self.src.read_bytes(), raw)
        p.export(self.out)
        self.assertIn(b"1 CHAR WINDOWS-1252\r\n", self.out.read_bytes())
        self.assertIn("René", imported(self.out.read_bytes())[0])

    def test_merge_and_history(self):
        raw = ANSEL + b"".join(b"0 @I%d@ INDI\r\n1 NAME Jos\xe2e /Wei\xcf/\r\n" % i
                              for i in [1, 2]) + b"0 TRLR\r\n"
        self.src.write_bytes(raw)
        p = Project(self.path, self.src)
        self.addCleanup(p.db.close)
        p.change("edit", p.s.replace("Jose\u0301", "René"))
        head = p.head
        with self.assertRaises(ValueError):
            p.change("bad", p.s.replace("René", "😀"))
        self.assertEqual(p.head, head)
        plan = Plan(p, "@I1@", "@I2@")
        plan.preview("@I1@", {k: ("A", "") for k in plan.fields})
        plan.commit(confirmed=True)
        p.change(step=-1)
        self.assertIn("@I2@", p.s)
        p.change(step=1)
        p.export(self.out)
        data = self.out.read_bytes()
        self.assertIn(b"Ren\xe2e /Wei\xcf/", data)
        self.assertNotIn(b"@I2@", data)
        self.assertEqual(self.src.read_bytes(), raw)

    def test_gui_choice(self):
        from app.ui import Window, QApplication, QMessageBox
        from PySide6.QtWidgets import QInputDialog
        app = QApplication.instance() or QApplication([])
        window = Window()
        self.addCleanup(window.close)
        self.src.write_bytes(HEAD + b"1 NOTE \xe9" + TAIL)
        with (patch.object(QInputDialog, "getItem", return_value=("WINDOWS-1252", True)),
              patch.object(QMessageBox, "exec", side_effect=[QMessageBox.No, QMessageBox.Yes])):
            window.choose_project(self.path, self.src)
            self.assertFalse(self.path.exists())
            window.choose_project(self.path, self.src)
            self.addCleanup(window.p.db.close)
            self.assertEqual(window.p.codec, "cp1252")
        app.processEvents()
