from app.ui import *
from app.publish import *
from app.ordering import person, ordered
from app.archive import save_document, update
from app.export_ui import ExportDialog
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from openpyxl import load_workbook
from docx import Document as Word
from PIL import Image
import os
from unittest.mock import patch
from app import privacy
import unittest, pypdfium2 as pdfium
from xml.etree import ElementTree as ET

app = QApplication.instance() or QApplication([])


def pdftext(raw):
    doc = pdfium.PdfDocument(raw)
    text = []
    for page in doc:
        obj = page.get_textpage()
        text.append(obj.get_text_bounded())
        obj.close()
        page.close()
    doc.close()
    return text


def zipped(raw):
    with ZipFile(io.BytesIO(raw)) as z:
        return b"\n".join(z.read(k) for k in z.namelist())


class Reports(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.folder = Path(d.name)
        self.source = self.folder / "fiction.ged"
        self.source.write_bytes(Path("examples/welcome.ged").read_bytes())
        self.p = p = Project(self.folder / "sample.gcs", self.source)
        self.addCleanup(p.db.close)
        self.orig = p.s
        self.root = Tree(p).find("@A@").i

    def window(self):
        w = Window()
        w.select(self.p)
        self.addCleanup(w.close)
        return w

    def pub(self, k="history", **kw):
        opts = dict(
            kind=k,
            living="include",
            years=False,
            contacts=True,
            notes=True,
            private=True,
            root=self.root,
        )
        opts.update(kw)
        return Publication(self.p, Options(**opts))

    def test_unicode(self):
        self.p.change(
            "names",
            self.orig.replace("Thomas /Bennett/", "Zoë /de Ábel/")
            .replace("Alice /Walker/", "alice /De Abel/")
            .replace("Henry /Bennett/", ""),
        )
        tree = Tree(self.p)
        seq = ordered(tree, "INDI")
        self.assertEqual([r.id for r in seq], ["@C@", "@D@", "@B@", "@A@", "@E@"])
        self.assertEqual(tree.text(), self.p.s)

    def test_family(self):
        self.p.change(
            "second",
            self.orig.replace(
                "0 TRLR",
                "0 @F2@ FAM\n1 HUSB @MISSING@\n1 WIFE @B@\n0 @F3@ FAM\n1 WIFE @A@\n1 HUSB @C@\n0 TRLR",
            ),
        )
        self.assertEqual(
            [n.id for n in ordered(Tree(self.p), "FAM")], ["@F3@", "@F@", "@F2@"]
        )

    def test_header_filter(self):
        w = self.window()
        w.nav.setCurrentRow(1)
        self.assertEqual(w.rows[0][1][0], "Bennett, Eleanor")
        w.table.horizontalHeader().sectionClicked.emit(0)
        self.assertEqual(w.rows[0][1][0], "Walker, Alice")
        w.query.setText("Bennett")
        self.assertEqual(w.rows[0][1][0], "Bennett, Thomas")
        w.table.horizontalHeader().sectionClicked.emit(1)
        self.assertEqual(len(w.rows), 4)
        self.assertEqual(self.p.s, self.orig)

    def test_scope(self):
        self.assertEqual(len(self.pub(scope="descendants").people), 3)
        f = Tree(self.p).find("@F@")
        self.assertEqual(len(self.pub(scope="family", root=f.i).people), 4)
        self.assertEqual(
            len(self.pub(scope="selected", selected={self.root}).people), 1
        )
        self.assertEqual(
            len(
                self.pub(
                    "validation", scope="filtered", filtered=self.p.results[:1]
                ).findings
            ),
            1,
        )

    def test_unchanged(self):
        p = self.p
        initial = p.path.read_bytes()
        s = self.source.read_bytes()
        for fmt, k in [
            ("pdf", "history"),
            ("docx", "person"),
            ("xlsx", "workbook"),
            ("svg", "chart"),
            ("png", "chart"),
            ("html", "website"),
            ("csv", "validation"),
            ("md", "validation"),
            ("ged", "data"),
            ("json", "data"),
        ]:
            path = self.folder / ("out." + fmt)
            data = None if k == "data" else generate(self.pub(k), fmt)
            save(p, path, fmt, data)
            self.assertTrue(path.stat().st_size)
            with self.assertRaises(FileExistsError):
                save(p, path, fmt, data)
        self.assertEqual(initial, p.path.read_bytes())
        self.assertEqual(s, self.source.read_bytes())
        self.assertEqual(self.p.head, 1)
        self.assertEqual((self.folder / "out.ged").read_bytes(), s)
        with self.assertRaises(ValueError):
            save(p, self.source, "ged")

    def test_all_pdf(self):
        for k, (_, formats) in kinds.items():
            if "pdf" in formats:
                self.assertTrue(generate(self.pub(k), "pdf").startswith(b"%PDF"))

    def test_pagination(self):
        self.p.change(
            "long",
            self.orig.replace(
                "Compare the register with the census.",
                "Long research note. " * 1500 + " LAST-PARAGRAPH",
            ),
        )
        pages = pdftext(generate(self.pub(cover=True), "pdf"))
        self.assertGreater(len(pages), 4)
        self.assertIn("LAST-PARAGRAPH", " ".join(pages))
        self.assertIn("Contents", " ".join(pages))

    def test_bilingual(self):
        for nl, caption in [(True, "Geboorte"), (False, "Birth")]:
            self.assertIn(
                caption, " ".join(pdftext(generate(self.pub("person", nl=nl), "pdf")))
            )

    def test_pages(self):
        for paper in ["A0", "A1", "A2", "A3", "A4", "Letter"]:
            raw = generate(self.pub("person", paper=paper, landscape=True), "pdf")
            doc = pdfium.PdfDocument(raw)
            a, b = doc[0].get_size()
            self.assertGreater(a, b)
            doc.close()

    def test_word(self):
        raw = generate(self.pub("history"), "docx")
        word = Word(io.BytesIO(raw))
        self.assertTrue(word.tables)
        self.assertTrue(
            any(p.style.name.startswith("Heading") for p in word.paragraphs)
        )
        self.assertIn(b"Whitby parish register", zipped(raw))

    def test_workbook(self):
        self.p.change(
            "formula", self.orig.replace("Thomas /Bennett/", "=2+2 /Bennett/")
        )
        book = load_workbook(io.BytesIO(generate(self.pub("workbook"), "xlsx")))
        self.assertEqual(len(book.worksheets), 11)
        for ws in book:
            self.assertEqual(ws.freeze_panes, "A2")
            self.assertTrue(ws.auto_filter.ref)
            self.assertTrue(ws["A1"].font.bold)
            self.assertEqual(ws["A1"].fill.fgColor.rgb[-6:], "087868")
            for n in range(2, min(4, ws.max_row + 1)):
                cell = ws.cell(n, 1)
                self.assertEqual(cell.fill.fgColor.rgb[-6:], "EBF5F4" if n % 2 else "FFFFFF")
                self.assertTrue(cell.alignment.wrap_text)
                self.assertEqual(cell.number_format, "@")
            for row in ws:
                for c in row:
                    self.assertNotEqual(c.data_type, "f")
        self.assertTrue(any(str(c.value).startswith("=2") for c in book["People"]["A"]))
        self.assertIn("ABT 1858", [c.value for c in book["Life Events"]["C"]])

    def test_chart(self):
        pub = self.pub("chart", scope="combined")
        svg = generate(pub, "svg")
        ET.fromstring(svg)
        self.assertIn(b"1881", svg)
        self.assertIn(b"polyline", svg)
        im = Image.open(io.BytesIO(generate(pub, "png")))
        self.assertGreater(im.width, 1500)

    def test_large_chart(self):
        from benchmark import fixture

        src = self.folder / "large.ged"
        src.write_text("".join(fixture(1000)))
        p = Project(self.folder / "big.gcs", src)
        self.addCleanup(p.db.close)
        o = Options(
            kind="chart",
            scope="descendants",
            root=Tree(p).find("@I1@").i,
            generations=4,
            tiled=True,
            living="include",
        )
        model = Publication(p, o)
        self.assertEqual(len(model.people), 121)
        result = generate(model, "pdf")
        doc = pdfium.PdfDocument(result)
        self.assertGreater(len(doc), 3)
        doc.close()
        self.assertGreater(generate(model, "svg").count(b"<text"), 240)

    def test_website(self):
        self.p.change(
            "malicious",
            self.orig.replace("Thomas", "</script><img src=x onerror=alert(1)>"),
        )
        raw = generate(self.pub("website"), "html")
        self.assertNotIn(b"</script><img", raw)
        self.assertNotIn(b"innerHTML", raw)
        self.assertIn(b"textContent", raw)
        self.assertIn(b"\\u003c", raw)

    def test_private(self):
        # Strict privacy must be tested independently of prior GUI launches.
        profile = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=profile))
        privacy.save(privacy.Policy("strict"))
        p = self.p
        p.change(
            "personal",
            self.orig.replace("Eleanor /Bennett/", "Sensitive /Testname/")
            .replace("Carpenter", "secret@example.org")
            .replace("Compare the register with the census.", "PRIVATENOTE"),
        )
        for kind, fmt in [
            ("website", "html"),
            ("history", "docx"),
            ("workbook", "xlsx"),
            ("chart", "svg"),
            ("history", "pdf"),
        ]:
            pub = Publication(p, Options(kind=kind, living="mask"))
            raw = generate(pub, fmt)
            scan = (
                zipped(raw)
                if fmt in ("xlsx", "docx")
                else " ".join(pdftext(raw)).encode()
                if fmt == "pdf"
                else raw
            )
            for secret in (
                b"Sensitive",
                b"Testname",
                b"PRIVATENOTE",
                b"26 AUG 1884",
                b"secret@example.org",
            ):
                self.assertNotIn(secret, scan)
        self.assertEqual(len(Publication(p, Options(living="exclude")).people), 3)

    def test_media(self):
        file = self.folder / "sample.png"
        Image.new("RGB", (90, 80), "red").save(file)
        self.p.change(
            "photo",
            self.orig.replace(
                "1 OCCU Carpenter", "1 OCCU Carpenter\n1 OBJE\n2 FILE sample.png"
            ),
        )
        save_document(
            self.p,
            "",
            {"title": "Register scan", "transcript": "Extract 1750"},
            file,
            True,
        )
        doc = self.pub("history", photos=True, documents=True, transcripts=True)
        self.assertEqual(len(doc.people[self.root]["images"]), 1)
        self.assertIn("Extract 1750", " ".join(pdftext(generate(doc, "pdf"))))
        self.assertTrue(
            b"word/media/"
            in str(ZipFile(io.BytesIO(generate(doc, "docx"))).namelist()).encode()
        )
        for fmt, k in [("html", "website"), ("docx", "history")]:
            default = Publication(
                self.p, Options(kind=k, photos=True, documents=True, transcripts=True)
            )
            self.assertFalse(default.docs)
            self.assertFalse(any(v["images"] for v in default.people.values()))

    def test_unknown(self):
        self.p.change(
            "untitled", self.orig.replace("1 NAME Thomas /Bennett/", "1 _CUSTOM Exact")
        )
        self.assertIn("Unnamed person", " ".join(pdftext(generate(self.pub(), "pdf"))))

    def test_individual_scope(self):
        pub = self.pub("person", scope="person", root=Tree(self.p).find("@C@").i)
        self.assertNotIn("Henry Bennett", str(pub.findings))

    def test_private_asset(self):
        file = self.folder / "scan.jpg"
        Image.new("RGB", (20, 30), "red").save(file)
        key = save_document(
            self.p,
            "",
            {"title": "Excluded Scan", "transcript": "private-only"},
            file,
            True,
        )
        safe = self.pub("website", private=False, documents=True, transcripts=True)
        self.assertNotIn(b"Excluded Scan", generate(safe, "html"))
        self.assertEqual(
            len(
                self.pub(
                    "website", private=False, documents=True, public_docs={key}
                ).docs
            ),
            1,
        )

    def test_filtered_resolved(self):
        old = next(r for r in self.p.results if r[2].startswith("Born after"))
        self.p.change("test", self.orig.replace("1877", "1970"))
        pub = self.pub(
            "validation",
            scope="filtered",
            filtered=[],
            archived=[(old, (1, "reviewed"))],
        )
        self.assertEqual(pub.findings[0][4], "Resolved")
        book = load_workbook(
            io.BytesIO(
                generate(self.pub("workbook", scope="filtered", filtered=[]), "xlsx")
            )
        )
        self.assertEqual(len(book.sheetnames), 2)

    def test_generation(self):
        pub = self.pub()
        for f in pub.families.values():
            self.assertEqual(len({pub.levels[i] for i in f["partners"]}), 1)
            self.assertTrue(
                all(
                    pub.levels[c] > pub.levels[a]
                    for c in f["children"]
                    for a in f["partners"]
                )
            )

    def test_sort_selectors(self):
        from app.graph import choices

        self.assertEqual(choices(Tree(self.p))[0][0], "@C@")
        w = self.window()
        d = Form(w, w.tree.find("@F@").i)
        self.assertEqual(d.links[0][1].itemData(1), "@C@")
        self.assertEqual(d.draft(), self.orig)

    def test_preview(self):
        w = self.window()
        w.nav.setCurrentRow(3)
        w.sev.setCurrentIndex(1)
        d = ExportDialog(w)
        d.preview()
        self.assertTrue(d.ready, d.msg.toPlainText())
        self.assertEqual(d.o.scope, "filtered")
        d.title.setText("Changed")
        self.assertFalse(d.ready)
        d.reject()
