from app.ui import *
from app import i18n
from app.network import Network, create
from app.merge import Plan
from app.matching import profiles, candidates, score
from app.wizard import Wizard
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

app = QApplication.instance() or QApplication([])


class Family(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.d = Path(folder.name)
        self.src = Path("examples/branches.ged")
        self.p = Project(self.d / "sample.gcs", self.src)
        self.addCleanup(self.p.db.close)
        self.orig = self.p.s

    def plan(self, keep="@I1@", both=False):
        plan = Plan(self.p, "@I1@", "@I2@")
        return plan.preview(
            keep, {k: ("both" if both else "A", "") for k in plan.fields}
        )

    def test_preview(self):
        m = self.plan()
        self.assertEqual(self.p.head, 1)
        self.assertEqual(m.text.count("0 @I1@ INDI"), 1)
        self.assertIn("ABT 1851", str(m.loss))
        self.assertNotIn("@I2@", m.text)
        self.assertIn("12 MAR 1850", m.text)
        self.assertFalse(list(self.d.glob("*.bak")))
        with self.assertRaises(ValueError):
            m.commit()

    def test_merge_fields(self):
        m = self.plan()
        m.commit(True)
        for value in (
            "_ARCHIVE Alpha",
            "_INDEX Beta",
            "_ANNOTATION Child",
            "Second household",
            "Known as John",
            "Listed in",
            "3 PAGE 12",
            "3 PAGE 24",
            "1 OBJE @M@",
            "1 _PERSON @I1@",
            "1 FAMS @F3@",
            "John /de Vries/",
        ):
            self.assertIn(value, self.p.s)
        self.assertEqual(self.p.s.count("1 CHIL @I1@"), 1)
        self.assertEqual(len(Tree(self.p).kind("FAM")), 3)
        self.assertEqual(len(self.p.marks["merge:2"]["originals"]), 2)
        self.assertEqual(len(list(self.d.glob("*.backups/*/snapshot.gcs"))), 1)

    def test_reverse_keep_both(self):
        m = self.plan("@I2@", True)
        m.commit(True)
        self.assertEqual(len(Tree(self.p).find("@I2@").all("BIRT")), 2)
        self.assertNotIn("@I1@", self.p.s)

    def test_verified(self):
        m = Plan(self.p, "@I1@", "@I2@")
        with self.assertRaises(ValueError):
            m.preview("@I1@", {})
        m.preview(
            "@I1@",
            {
                k: ("manual", "15 MAR 1850") if k[1] == "DATE" else ("B", "")
                for k in m.fields
            },
        )
        self.assertIn("15 MAR 1850", m.text)
        self.assertIn("1 NAME John /de Vries/", m.text)

    def test_reopen(self):
        self.plan().commit(True)
        merged = self.p.s
        self.p.db.close()
        for step, expected in [(-1, self.orig), (1, merged)]:
            p = Project(self.p.path)
            p.change(step=step)
            self.assertEqual(p.s, expected)
            p.db.close()
        p = Project(self.p.path)
        p.export(self.d / "final.ged")
        p.db.close()
        self.assertEqual((self.d / "final.ged").read_bytes(), merged.encode())
        self.assertEqual(self.src.read_bytes(), self.orig.encode())

    def test_rollback(self):
        m = self.plan()
        with patch.object(m, "verify", side_effect=ValueError("forced")):
            with self.assertRaises(ValueError):
                m.commit(True)
        self.p.load()
        self.assertEqual(self.p.s, self.orig)
        self.assertEqual(len(self.p.history()), 1)

    def test_stale(self):
        m = self.plan()
        self.p.change("test", self.orig.replace("Beta", "Gamma"))
        with self.assertRaises(ValueError):
            m.commit(True)

    def test_second_direction_self_link(self):
        self.p.change(
            "test", self.orig.replace("1 _INDEX Beta", "1 _INDEX Beta\n1 ASSO @I1@")
        )
        with self.assertRaisesRegex(ValueError, "same person"):
            self.plan()

    def test_broken_custom_pointer(self):
        self.p.change("test", self.orig.replace("1 _PERSON @I2@", "? _PERSON @I2@"))
        with self.assertRaisesRegex(ValueError, "Unreadable"):
            self.plan()

    def test_similar_family(self):
        self.p.change("test", self.orig.replace("1 WIFE @I6@", "1 WIFE @I5@"))
        self.plan().commit(True)
        self.assertIn("Similar families", str(self.p.results))
        self.assertEqual(len(Tree(self.p).kind("FAM")), 3)

    def test_alternate(self):
        self.p.change("test", self.orig.replace("John /de Vries/", "Jan /de Vries/"))
        a, b = list(profiles(self.p.rs, {}).values())[:2]
        self.assertIn("Alternative name", str(score(a, b, {})))

    def test_settings(self):
        self.p.change("settings", settings=self.p.settings | {"threshold": 98})
        self.assertNotIn("Possible duplicate", str(self.p.results))
        self.p.change(step=-1)
        self.assertIn("Possible duplicate", str(self.p.results))

    def test_descendant(self):
        with self.assertRaisesRegex(ValueError, "ancestor"):
            Plan(self.p, "@I3@", "@I7@").preview("@I3@", {})

    def test_partners(self):
        m = Plan(self.p, "@I1@", "@I5@")
        with self.assertRaisesRegex(ValueError, "roles"):
            m.preview("@I1@", {k: ("A", "") for k in m.fields})

    def test_custom(self):
        self.p.change("test", self.orig.replace("_INDEX", "_ARCHIVE"))
        # A previous window may have selected either interface language.
        for code, expected in (
            ("en", "_ARCHIVE · Conflicting custom fields require expert review."),
            ("nl", "_ARCHIVE · Afwijkende aangepaste velden vereisen beoordeling."),
        ):
            with self.subTest(language=code), patch.object(i18n, "current", code):
                with self.assertRaises(ValueError) as raised:
                    self.plan()
                self.assertEqual(str(raised.exception), expected)

    def test_text_ref(self):
        self.p.change(
            "test", self.orig.replace("1 _PERSON @I2@", "1 _PERSON list @I2@")
        )
        with self.assertRaisesRegex(ValueError, "embedded"):
            self.plan()

    def test_unrelated_error(self):
        self.p.change(
            "test", self.orig.replace("1 NAME Els", "1 DEAT\n2 DATE 1800\n1 NAME Els")
        )
        self.plan().commit(True)
        self.assertIn("Born after death", str(self.p.results))

    def test_new_error(self):
        self.p.change("test", self.orig.replace("DATE 1918", "DATE 1800"))
        with self.assertRaisesRegex(ValueError, "new error"):
            self.plan()

    def test_decisions(self):
        p = self.p
        item = next(
            r
            for r in p.results
            if r[2].startswith("Possible")
            and r[3] == "@I1@"
            and p.rs[r[1]][0].id == "@I9@"
        )
        p.change("review", marks={item[-1]: 1, "pair:" + item[-1]: "different"})
        self.plan().commit(True)
        result = next(
            r for r in p.results if r[2].startswith("Possible") and r[3] == "@I1@"
        )
        self.assertEqual(p.marks["pair:" + result[-1]], "different")

    def test_scoring(self):
        data = profiles(self.p.rs, {})
        pairs = list(candidates(data, {}))
        self.assertGreaterEqual(len(pairs), 3)
        a, b = list(data.values())[:2]
        s, reasons = score(a, b, {})
        self.assertIn("variant", str(reasons))
        self.assertTrue(any(v < 0 for _, v in reasons))
        conflict = b[:]
        conflict[4] = span("1700")
        self.assertLess(score(a, conflict, {})[0], s)
        absent = b[:]
        absent[4] = None
        self.assertFalse(any("Birth dates" in k for k, v in score(a, absent, {})[1]))

    def test_spelling(self):
        from app.matching import canonical, dictionary

        d = dictionary({"variants": "Jan Jean John"})
        self.assertEqual(canonical("Jan /Dijck/", d), canonical("Jean /Dyk/", d))

    def test_creation(self):
        p = self.p
        s, key = create(p, "Ada", "Dijk", "about 1850")
        self.assertEqual(key, "@I10@")
        p.change("person", s)
        s, x = create(p, "Fred", "Dijk", anchor=key, relation="child", ped="ADOPTED")
        p.change("new family", s)
        tree = Tree(p)
        family = tree.find(tree.find(x).val("FAMC"))
        self.assertEqual(family.val("HUSB"), key)
        self.assertEqual(family.val("CHIL"), x)
        self.assertEqual(tree.find(key).val("FAMS"), family.id)
        self.assertEqual(tree.find(x).get("FAMC").val("PEDI"), "ADOPTED")
        p.change(step=-1)
        self.assertNotIn(x, p.s)
        p.change(step=1)
        self.assertEqual(s, p.s)

    def test_link(self):
        s, x = create(
            self.p, anchor="@I1@", relation="child", existing="@I9@", family="@F2@"
        )
        self.assertEqual(s.count(" INDI"), 9)
        self.assertIn("1 CHIL @I9@", s)
        self.assertIn("1 FAMC @F2@", next(r.raw() for r in parse(s) if r[0].id == x))

    def test_graph(self):
        self.plan().commit(True)
        tree = Tree(self.p)
        net = Network(tree)
        root = tree.find("@I1@").i
        levels, links = net.visible(root, 3, 3)
        self.assertEqual(len(levels), 7)
        self.assertEqual(sum(r[2] == 0 and root in r[:2] for r in links), 2)
        self.assertEqual(set(x[3] for x in links if x[2]), {"BIRTH", "ADOPTED"})
        self.assertEqual(len(net.visible(root, 1, 3)[0]), 3)
        self.assertEqual(len(net.visible(root, 2, 3)[0]), 3)
        self.assertEqual(len(net.visible(root, 0, 3, {root})[0]), 1)

    def test_shared(self):
        self.p.change(
            "shared",
            self.orig.replace(
                "0 TRLR", "0 @F4@ FAM\n1 HUSB @I7@\n1 WIFE @I8@\n1 CHIL @I9@\n0 TRLR"
            ),
        )
        tree = Tree(self.p)
        net = Network(tree)
        levels, links = net.visible(tree.find("@I9@").i, 1, 5)
        shared = tree.find("@I3@").i
        self.assertEqual(sum(x[0] == shared for x in links), 2)
        self.assertEqual(len(levels), 9)

    def test_cycles_and_limits(self):
        self.p.change(
            "broken",
            self.orig.replace("1 CHIL @I7@", "1 CHIL @I3@\n1 CHIL @bad@\n1 CHIL @I7@"),
        )
        tree = Tree(self.p)
        net = Network(tree)
        i = tree.find("@I3@").i
        levels, _ = net.visible(i, 3, 12, limit=4)
        self.assertEqual(len(levels), 4)
        self.assertTrue(net.truncated)

    def test_tree_ui(self):
        w = Window()
        w.select(self.p)
        w.nav.setCurrentRow(8)
        w.show()
        app.processEvents()
        g = w.graph
        g.setRoot(g.root, 1)
        g.toggle(g.root)
        self.assertEqual(len(g.cards), 1)
        g.toggle(g.root)
        self.assertTrue(len(g.cards) > 1)
        d = Creation(w)
        d.inputs[0].setText("John")
        d.inputs[1].setText("de Vries")
        self.assertTrue(d.warning.text())
        w.close()

    def test_wizard(self):
        w = Window()
        w.select(self.p)
        d = Wizard(w, [w.tree.find(x) for x in ("@I1@", "@I2@")])
        d.advance()
        d.keep.setCurrentIndex(1)
        for c, _ in d.fields.values():
            c.setCurrentIndex(1)
        d.advance()
        self.assertEqual(d.step, 2)
        d.advance()
        self.assertFalse(d.next.isEnabled())
        d.reject()
        self.assertEqual(self.p.head, 1)
        w.close()
