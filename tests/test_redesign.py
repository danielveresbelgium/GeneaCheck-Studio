from app.ui import *
from app import widgets
from tempfile import TemporaryDirectory
import unittest

app = QApplication.instance() or QApplication([])


class Redesign(unittest.TestCase):
    def setUp(self):
        d = TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.dir = Path(d.name)
        self.src = Path("examples/welcome.ged")
        self.p = p = Project(self.dir / "test.gcs", self.src)
        self.addCleanup(p.db.close)
        self.w = Window()
        widgets.nl = False
        self.w.select(p)
        self.addCleanup(self.w.close)

    def person(self, x):
        return Tree(self.p).find(x)

    def issue(self, kind):
        item = next(r for r in self.p.results if r[2].startswith(kind))
        return (Comparison if kind == "Possible" else Form)(self.w, item[1], item)

    def family(self):
        return Form(self.w, self.person("@F@").i)

    def test_english(self):
        w = self.w
        self.assertEqual(
            [w.nav.item(j).text().strip() for j in range(8)],
            [
                "Overview",
                "People",
                "Families",
                "Findings",
                "Duplicates",
                "Sources",
                "History",
                "Settings",
            ],
        )
        for j in range(8):
            w.nav.setCurrentRow(j)
            app.processEvents()
            if j in (3, 4):
                self.assertTrue(w.rows)
                for key, vals in w.rows:
                    self.assertNotIn("@", " ".join(vals))
                    self.assertNotIn("|", " ".join(vals))
                    self.assertIn(
                        vals[0],
                        ["Error", "Warning", "Missing Information", "Information"],
                    )
                self.assertEqual(
                    w.table.cellWidget(0, 4).text(),
                    "Review Issue" if j == 3 else "Compare",
                )
        for fixture in ["family", "errors", "seven", "welcome"]:
            p = Project(self.dir / (fixture + ".gcs"), "examples/" + fixture + ".ged")
            for item in p.results:
                self.assertNotIn("|", describe(Tree(p), item)[1])
            p.db.close()

    def test_filters(self):
        w = self.w
        w.nav.setCurrentRow(3)
        w.sev.setCurrentIndex(2)
        self.assertTrue(all(v[0] == "Warning" for _, v in w.rows))
        w.kind.setCurrentText("Parent born after child")
        self.assertEqual(len(w.rows), 2)
        w.person.setCurrentText("Bennett, Henry")
        self.assertEqual(len(w.rows), 1)
        w.status.setCurrentIndex(2)
        self.assertFalse(w.rows)

    def test_forms(self):
        for r in Tree(self.p).roots:
            if r.tag in ("INDI", "FAM", "SOUR"):
                d = Form(self.w, r.i)
                self.assertEqual(self.p.s, d.draft())
                self.assertEqual(self.p.s, d.draft())
        f = self.family()
        self.assertIn("Bennett, Thomas", f.links[0][1].currentText())
        d = Form(self.w, self.person("@A@").i)
        self.assertEqual(d.given.text(), "Thomas")
        d.surname.setText("Bennet")
        d.fields[(d.i, "BAPM", "DATE")].setText("about 1850")
        d.fields[(d.i, "BAPM", "PLAC")].setText("York")
        d.apply(False)
        self.assertEqual(self.p.head, 1)
        d.apply(True)
        self.assertIn("Thomas /Bennet/", self.p.s)
        self.assertIn("1 BAPM\n2 DATE ABT 1850\n2 PLAC York", self.p.s)

    def test_direct_and_export(self):
        p = self.p
        orig = self.src.read_bytes()
        d = self.issue("Parent born")
        idx = self.person("@A@").i
        self.assertIn("-7.5", describe(d.tree, d.item)[1])
        d.fields[(idx, "BIRT", "DATE")].setText("12 March 1852")
        d.note.setText("Synthetic test")
        d.apply(False)
        self.assertEqual(p.head, 1)
        self.assertIn("No longer", d.feedback.text())
        d.apply(True)
        self.assertFalse(any(x[2].startswith("Parent born") for x in p.results))
        self.w.nav.setCurrentRow(3)
        self.w.status.setCurrentIndex(4)
        self.assertEqual(len(self.w.rows), 3)
        dest = self.dir / "out.ged"
        p.export(dest)
        self.assertEqual(dest.read_bytes(), orig.replace(b"1892", b"1852"))
        self.assertEqual(orig, self.src.read_bytes())
        p.change(step=-1)
        self.assertNotIn("_resolved", p.marks)
        p.change(step=1)
        self.assertEqual(len(p.marks["_resolved"]), 3)

    def test_replace_remove_undo(self):
        p = self.p
        orig = p.s
        d = self.family()
        c = d.links[0][1]
        c.setCurrentIndex(c.findData("@D@"))
        d.apply(True)
        self.assertEqual(p.head, 2)
        self.assertEqual(self.person("@D@").val("FAMS"), "@F@")
        self.assertFalse(self.person("@A@").val("FAMS"))
        self.assertEqual(self.person("@F@").val("HUSB"), "@D@")
        saved = p.s
        p.change(step=-1)
        self.assertEqual(orig, p.s)
        p.change(step=1)
        self.assertEqual(saved, p.s)
        d = self.family()
        d.links[2][1].setCurrentIndex(0)
        d.apply(True)
        self.assertFalse(self.person("@C@").val("FAMC"))
        self.assertEqual(self.person("@F@").val("CHIL"), "@E@")
        self.assertEqual(len(list(self.dir.glob("*.bak"))), 4)

    def test_multiple_and_adopted(self):
        p = self.p
        p.change(
            "extra",
            p.s.replace("0 TRLR", "0 @F2@ FAM\n1 HUSB @A@\n0 TRLR").replace(
                "1 FAMS @F@", "1 FAMS @F@\n1 FAMS @F2@", 1
            ),
        )
        d = self.family()
        d.links[0][1].setCurrentIndex(0)
        d.links[2][2].setCurrentText("Adopted")
        d.apply(True)
        self.assertEqual(self.person("@A@").val("FAMS"), "@F2@")
        self.assertEqual(self.person("@C@").get("FAMC").val("PEDI"), "ADOPTED")

    def test_cycle(self):
        p = self.p
        p.change(
            "extra", p.s.replace("0 TRLR", "0 @F2@ FAM\n1 HUSB @D@\n1 CHIL @A@\n0 TRLR")
        )
        d = self.family()
        d.links[-1][1].setCurrentIndex(d.links[-1][1].findData("@D@"))
        with self.assertRaisesRegex(ValueError, "ancestor"):
            d.draft()
        self.assertEqual(p.head, 2)

    def test_review(self):
        p = self.p
        d = self.issue("Born after")
        self.assertEqual(d.status.count(), 3)
        d.note.setText("Check parish register")
        d.status.setCurrentIndex(2)
        d.apply(True)
        reopened = Project(p.path)
        self.addCleanup(reopened.db.close)
        self.assertEqual(reopened.marks[d.item[-1]], 2)
        self.assertEqual(reopened.marks["note:" + d.item[-1]], "Check parish register")
        d = self.issue("Born after")
        d.fields[(d.i, "BIRT", "PLAC")].setText("Hull")
        d.apply(True)
        self.assertFalse(p.marks.get("_resolved"))
        self.assertEqual(self.issue("Born after").status.currentIndex(), 2)

    def test_duplicate(self):
        d = self.issue("Possible")
        self.assertEqual(set(d.matches), {0, 1, 2})
        before = self.p.s
        d.decide(1)
        self.assertEqual(before, self.p.s)
        self.assertEqual(self.p.marks["pair:" + d.item[-1]], "different")
        d = self.issue("Possible")
        d.decide(0)
        self.assertEqual(self.p.marks["pair:" + d.item[-1]], "deferred")

    def test_unreadable_is_not_resolved(self):
        d = self.issue("Born after")
        d.fields[(d.i, "DEAT", "DATE")].setText("unknown")
        d.apply(False)
        self.assertIn("cannot be confirmed", d.feedback.text())
        d.apply(True)
        self.assertFalse(self.p.marks.get("_resolved"))

    def test_cancel_and_repeated_preview(self):
        d = Form(self.w, self.person("@E@").i)
        w = d.fields[(d.i, "DEAT", "DATE")]
        w.setText("1901")
        d.apply(False)
        w.setText("1877")
        self.assertEqual(d.draft(), self.p.s)
        d.reject()
        self.assertEqual(self.p.head, 1)

    def test_unknown(self):
        p = self.p
        p.change(
            "custom",
            p.s.replace("1 CHIL @C@", "1 CHIL @C@\n2 _SPECIAL raw").replace(
                "2 DATE 12 MAR", "2 _FOO xxx\n2 DATE 12 MAR"
            ),
        )
        d = self.family()
        d.links[2][1].setCurrentIndex(0)
        with self.assertRaisesRegex(ValueError, "extra details"):
            d.draft()
        before = p.s
        d = self.issue("Parent born")
        d.fields[(self.person("@A@").i, "BIRT", "DATE")].setText("1850–1852")
        d.apply(True)
        self.assertEqual(p.s, before.replace("12 MAR 1892", "BET 1850 AND 1852"))
        backup = Project(sorted(self.dir.glob("*.bak"))[-1])
        self.addCleanup(backup.db.close)
        self.assertEqual(backup.s, before)

    def test_old_fixtures(self):
        for s in ["errors", "family", "seven", "legacy"]:
            p = Project(self.dir / (s + ".gcs"), "examples/" + s + ".ged")
            self.assertEqual(Tree(p).text(), p.s)
            p.db.close()
