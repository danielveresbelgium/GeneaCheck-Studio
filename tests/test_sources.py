from app.ui import *
from app.library import Source, Cite, Document, Research
from app.viewer import Viewer, text_file
from app.archive import *
from app.kinship import layout, repeats, consolidate
from app.network import Network
from app.graph import Creation
from PySide6.QtCore import QPointF, QPoint, QEvent
from PySide6.QtGui import QWheelEvent, QPdfWriter, QPainter, QImage
import unittest, tempfile, shutil, sqlite3

app = QApplication.instance() or QApplication([])


def wheel(w, delta=-120):
    center = w.rect().center()
    e = QWheelEvent(
        QPointF(center),
        QPointF(w.mapToGlobal(center)),
        QPoint(),
        QPoint(0, delta),
        Qt.NoButton,
        Qt.NoModifier,
        Qt.ScrollUpdate,
        False,
    )
    QApplication.sendEvent(w, e)
    app.processEvents()
    return e.isAccepted()


def makepdf(path):
    doc = QPdfWriter(str(path))
    doc.setResolution(96)
    p = QPainter(doc)
    p.drawText(120, 120, "First page")
    doc.newPage()
    p.drawText(120, 120, "Second page")
    p.end()


class Sources(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.file = self.d / "archive.txt"
        self.file.write_text("First transcript", encoding="utf8")
        self.p = Project(self.d / "test.gcs", "examples/welcome.ged")
        self.addCleanup(self.p.db.close)
        self.orig = self.p.s

    def window(self):
        w = Window()
        w.select(self.p)
        self.addCleanup(w.close)
        return w

    def test_partner(self):
        tree = Tree(self.p)
        root = tree.find("@A@").i
        levels, links = Network(tree).visible(root, 3, 3)
        coords, paths = layout(levels, links, tree)
        kind, pts, year = paths[0]
        self.assertEqual((kind, year), ("marriage", "1881"))
        self.assertEqual(pts[0][1], pts[1][1])
        mid = ((pts[0][0] + pts[1][0]) / 2, pts[0][1])
        self.assertTrue(all(points[0] == mid for k, points, d in paths if k == "child"))
        self.p.change("test", self.orig.replace("1 MARR", "1 EVEN"))
        self.assertEqual(layout(levels, links, Tree(self.p))[1][0][0], "partners")

    def test_multiple_partners(self):
        from app.network import create

        s, key = create(
            self.p, "Mia", "Test", anchor="@A@", relation="partner", slot="WIFE"
        )
        self.p.change("test", s)
        tree = Tree(self.p)
        coords, paths = layout(*Network(tree).visible(tree.find("@A@").i, 3, 3), tree)
        self.assertEqual({k for k, _, _ in paths}, {"marriage", "partners", "child"})
        for k, points, _ in paths:
            if k != "child":
                self.assertEqual(points[0][1], points[1][1])

    def test_closed_wheel(self):
        w = self.window()
        d = Form(w, w.tree.find("@F@").i)
        d.resize(750, 420)
        d.show()
        app.processEvents()
        for _, combo, ped, *_ in d.links:
            for c in [combo, ped]:
                if c is None:
                    continue
                old = c.currentIndex()
                self.assertFalse(wheel(c))
                self.assertEqual(old, c.currentIndex())
        self.assertEqual(d.draft(), self.orig)
        d.reject()

    def test_popup(self):
        w = self.window()
        d = Form(w, w.tree.find("@F@").i)
        d.show()
        c = d.links[2][1]
        c.addItems([str(j) for j in range(120)])
        c.setMaxVisibleItems(8)
        # Qt can still be painting a temporary animation window at the first event.
        effect = Qt.UIEffect.UI_AnimateCombo
        self.addCleanup(app.setEffectEnabled, effect, app.isEffectEnabled(effect))
        app.setEffectEnabled(effect, False)
        c.showPopup()
        app.processEvents()
        a = c.view().verticalScrollBar()
        a.setValue(0)
        self.assertTrue(c.view().isVisible())
        wheel(c.view().viewport())
        self.assertGreater(a.value(), 0)
        c.hidePopup()
        d.reject()

    def test_repeated_wheel(self):
        w = self.window()
        d = Form(w, w.tree.find("@F@").i)
        d.show()
        app.processEvents()
        for _ in range(2):
            wheel(d.links[3][1], 120)
        self.assertEqual(d.links[3][1].currentData(), "@E@")
        self.assertNotEqual(d.links[2][1].currentData(), d.links[3][1].currentData())
        d.reject()

    def test_source_guard(self):
        with self.assertRaises(ValueError):
            self.p.change("test", self.orig.replace("0 @S1@ SOUR", "0 @S9@ SOUR"))
        self.assertEqual(self.p.head, 1)

    def test_document_form(self):
        w = self.window()
        d = Document(w)
        d.setfile(self.file)
        d.storage.setCurrentIndex(1)
        d.save()
        self.assertEqual(self.p.research["documents"][d.key]["filename"], "archive.txt")
        other = Document(w)
        other.setfile(self.file)
        self.assertTrue(other.same.text())

    def test_citation_ui(self):
        w = self.window()
        d = Cite(w, "@S1@", "@B@/BIRT:1")
        d.fields["PAGE"].setText("71")
        d.save()
        self.assertEqual(location(Tree(self.p), d.addr).val("PAGE"), "71")

    def test_research_ui(self):
        w = self.window()
        d = Research(w, "tasks", target="@C@/BIRT:1")
        d.fields["title"].setText("Check birth")
        d.save()
        w.nav.setCurrentRow(10)
        app.processEvents()
        self.assertEqual(len(w.library.rows), 1)
        w.library.filter.setCurrentIndex(4)
        self.assertFalse(w.library.rows)
        w.library.filter.setCurrentIndex(0)
        w.library.search.setText("birth")
        self.assertEqual(len(w.library.rows), 1)

    def test_accidental(self):
        w = self.window()
        d = Form(w, w.tree.find("@F@").i)
        other = d.links[3][1]
        other.setCurrentIndex(other.findData("@C@"))
        self.assertEqual(d.links[2][2].currentData(), "BIRTH")
        self.assertEqual(d.links[3][2].currentData(), "")
        with self.assertRaises(ValueError):
            d.draft()
        self.assertEqual(self.p.s, self.orig)

    def test_duplicate_link(self):
        p = self.p
        p.change(
            "test",
            p.s.replace(
                "1 CHIL @C@", "1 CHIL @C@\n2 NOTE first\n1 CHIL @C@\n2 NOTE second"
            ),
        )
        self.assertIn("Repeated family link", str(p.results))
        tree = Tree(p)
        f = tree.find("@F@")
        self.assertEqual(repeats(f), [("CHIL", "@C@")])
        s = consolidate(tree, f, "CHIL", "@C@")
        self.assertEqual(s.count("1 CHIL @C@"), 1)
        self.assertIn("2 NOTE first\n2 NOTE second", s)
        self.assertEqual(p.s.count("1 CHIL @C@"), 2)
        p.change("review", s)
        p.change(step=-1)
        self.assertEqual(p.s.count("1 CHIL @C@"), 2)

    def test_reverse_repeat(self):
        p = self.p
        p.change(
            "test",
            p.s.replace("2 PEDI BIRTH", "2 PEDI BIRTH\n1 FAMC @F@\n2 PEDI ADOPTED"),
        )
        tree = Tree(p)
        with self.assertRaises(ValueError):
            consolidate(tree, tree.find("@C@"), "FAMC", "@F@")
        with self.assertRaises(ValueError):
            tree.family(tree.find("@F@"), [("CHIL", "@C@", None)])

    def test_source(self):
        p = self.p
        x = save_source(
            p,
            "",
            {
                "TITL": "Register",
                "REPO": "County archive",
                "NOTE": "line one\nline two",
                "_TYPE": "Book",
                "REFN": "R21",
            },
        )
        save_source(
            p, x, {"TITL": "Edited register", "_URL": "https://example.invalid/"}
        )
        tree = Tree(p)
        values = source_values(tree, tree.find(x))
        self.assertEqual(values["REPO"], "County archive")
        self.assertEqual(values["NOTE"], "line one\nline two")
        self.assertEqual(values["REFN"], "R21")
        p.change(step=-1)
        self.assertNotIn("Edited register", p.s)
        p.change(step=1)
        self.assertIn("Edited register", p.s)

    def test_custom_source(self):
        p = self.p
        p.change(
            "custom",
            p.s.replace("1 TITL Whitby", "1 _CUSTOM raw\n2 _ID 004\n1 TITL Whitby"),
        )
        old = p.s
        save_source(p, "@S1@", {"TITL": "Register"})
        self.assertEqual(
            p.s, old.replace("Whitby parish register, volume 4", "Register")
        )

    def test_cite(self):
        p = self.p
        addr = "@A@/BIRT:1"
        key = save_citation(
            p,
            "@S2@",
            addr,
            {
                "PAGE": "23",
                "_ENTRY": "c",
                "NOTE": "Unsure",
                "TEXT": "a\nb",
                "QUAY": "2",
            },
        )
        save_citation(p, "@S2@", key, {"PAGE": "24"}, True)
        tree = Tree(p)
        n = location(tree, key)
        self.assertEqual(citation_values(n)["TEXT"], "a\nb")
        self.assertEqual(n.val("PAGE"), "24")
        self.assertEqual(len(location(tree, addr).all("SOUR")), 2)
        self.assertFalse(p.research["evidence"])
        save_citation(p, "@S2@", "@F@/MARR:1", {"PAGE": "11"})
        save_citation(p, "@S1@", "@C@/NAME:1", {"PAGE": "12"})
        self.assertIn("2 SOUR @S1@\n3 PAGE 12", p.s)
        before = p.s
        p.export(self.d / "copy.ged")
        self.assertEqual((self.d / "copy.ged").read_bytes(), before.encode())
        self.assertEqual(Path(p.source).read_bytes(), self.orig.encode())

    def test_delete(self):
        with self.assertRaises(ValueError):
            delete_source(self.p, "@S1@")
        x = save_source(self.p, "", {"TITL": "Unused"})
        delete_source(self.p, x)
        self.assertNotIn(x, self.p.s)
        self.p.change(step=-1)
        self.assertIn(x, self.p.s)

    def test_document(self):
        p = self.p
        x = save_document(p, "", {"title": "Log"}, self.file)
        y = save_document(p, "", {"title": "Copy"}, self.file, True)
        self.assertEqual(
            p.research["documents"][x]["sha"], p.research["documents"][y]["sha"]
        )
        self.assertEqual(
            document_path(p, p.research["documents"][y]).read_bytes(),
            self.file.read_bytes(),
        )
        self.assertEqual(p.s, self.orig)
        p.change(step=-1)
        self.assertNotIn(y, p.research["documents"])
        p.change(step=1)
        self.assertIn(y, p.research["documents"])

    def test_missing(self):
        p = self.p
        k = save_document(p, "", {"title": "Log"}, self.file)
        other = self.d / "moved.md"
        self.file.rename(other)
        self.assertIn(
            "Missing document", str(list(research_checks(p, Tree(p), events)))
        )
        self.file.write_text("Different")
        with self.assertRaises(ValueError):
            save_document(p, k, {}, self.file)
        save_document(p, k, {}, other)
        self.assertEqual(document_path(p, p.research["documents"][k]), other.resolve(strict=True))

    def test_portable(self):
        p = self.p
        k = save_document(p, "", {"title": "Log"}, self.file, True)
        p.db.close()
        dest = self.d / "move"
        dest.mkdir()
        shutil.move(p.path, dest)
        shutil.move(self.d / "test.gcs.documents", dest)
        q = Project(dest / "test.gcs")
        self.addCleanup(q.db.close)
        self.assertEqual(
            document_path(q, q.research["documents"][k]).read_text(), "First transcript"
        )

    def test_task(self):
        p = self.p
        key = update(
            p, "tasks", "", {"title": "Check", "target": "@A@", "status": 0}, "Task"
        )
        update(p, "tasks", key, {"status": 3}, "Done")
        q = Project(p.path)
        self.addCleanup(q.db.close)
        self.assertEqual(q.research["tasks"][key]["completed"], today())
        q.change(step=-1)
        self.assertEqual(q.research["tasks"][key]["completed"], "")

    def test_assess(self):
        p = self.p
        before = p.results
        key = update(
            p,
            "evidence",
            "",
            {"title": "Birth", "status": 4, "target": "@A@/BIRT:1"},
            "Evidence",
        )
        q = Project(p.path)
        self.addCleanup(q.db.close)
        self.assertEqual(q.research["evidence"][key]["status"], 4)
        self.assertEqual(before, p.results)
        self.assertIn(
            "Conflicting evidence", str(list(research_checks(p, Tree(p), events)))
        )

    def test_migration(self):
        p = self.p
        self.assertNotIn("_research", p.marks)
        self.assertEqual(p.research["schema"], 1)
        update(p, "tasks", "", {"title": "Check"}, "Task")
        self.assertIn("_research", p.marks)
        p.change(step=-1)
        self.assertEqual(p.head, 1)
        self.assertFalse(p.research["tasks"])

    def test_checks(self):
        p = self.p
        save_source(p, "", {"TITL": "York household census, 1891"})
        p.change("broken", p.s.replace("1 SOUR @S1@", "1 SOUR @MISSING@"))
        checks = list(research_checks(p, Tree(p), events))
        for desc in (
            "Broken source",
            "Incomplete citation",
            "Event without",
            "Similar source",
            "Uncited source",
        ):
            self.assertIn(desc, str(checks))
        self.assertFalse(
            any(level == 0 and msg.startswith("Event") for level, msg, *_ in checks)
        )

    def test_transcript(self):
        w = self.window()
        k = save_document(self.p, "", {"title": "Text"}, self.file)
        d = Viewer(w, self.p, k)
        d.trans.setPlainText(text_file(self.file))
        d.save()
        d.reject()
        q = Project(self.p.path)
        self.addCleanup(q.db.close)
        self.assertEqual(q.research["documents"][k]["transcript"], "First transcript")

    def test_pdf(self):
        w = self.window()
        file = self.d / "example.pdf"
        makepdf(file)
        k = save_document(self.p, "", {"title": "PDF"}, file)
        d = Viewer(w, self.p, k)
        d.page.stepUp()
        d.widthFit()
        self.assertEqual(d.page.value(), 2)
        self.assertGreater(d.scene.width(), 100)
        d.reject()

    def test_images(self):
        w = self.window()
        for ext in (".png", ".jpg", ".webp", ".tiff"):
            im = QImage(100, 200, QImage.Format_RGB32)
            im.fill(Qt.white)
            file = self.d / ("sample" + ext)
            self.assertTrue(im.save(str(file)))
            k = save_document(self.p, "", {"title": "Image"}, file)
            d = Viewer(w, self.p, k)
            d.rotate()
            self.assertEqual(d.scene.width(), 200)
            d.reject()

    def test_pages(self):
        w = self.window()
        for page in [5, 9, 10]:
            w.nav.setCurrentRow(page)
            app.processEvents()
        for d in [
            Source(w),
            Document(w),
            Cite(w),
            Research(w, "tasks"),
            Research(w, "evidence"),
        ]:
            d.show()
            app.processEvents()
            d.reject()
