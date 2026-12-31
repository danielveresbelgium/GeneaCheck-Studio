import os
from unittest.mock import patch
from app import privacy
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.api import ALL, Core
from app.agent import View


class NameSearch(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        src = Path(tmp.name) / "names.ged"
        src.write_text("""0 HEAD
1 GEDC
2 VERS 7.0
0 @V@ INDI
1 NAME Alexander /Vinck/
0 @A@ INDI
1 NAME Alexander /Fictoria/
1 BIRT
2 DATE 1821
0 @TEST53@ INDI
1 NAME Alexander /Fictoria/
1 BIRT
2 DATE 1881
1 NAME Alex /De Vos/
2 NICK Lex
1 ALIA Sasha Example
1 ALIA @V@
0 @B@ INDI
1 NAME José Marie /Meer Bakker/
2 SPFX Van der
1 NAME Anna /Van den Berg/
0 @C@ INDI
1 NAME Alexander /Fictora/
0 TRLR
""", encoding="utf8")
        self.c = Core(src.with_suffix(".gcs"), ALL, gedcom=src)
        self.addCleanup(self.c.__exit__, None, None, None)

    def ids(self, q, **kw):
        return [r["id"] for r in self.c.search(q, **kw)]

    def test_order_and_duplicates(self):
        for q in ("Alexander Fictoria", "Fictoria Alexander", "Fictoria, Alexander",
                  "Alexander /Fictoria/", "alexander fictoria", " FICTORIA,  Aléxander "):
            with self.subTest(q=q):
                rows = self.c.search(q)
                self.assertEqual([r["id"] for r in rows], ["@A@", "@TEST53@"])
                self.assertTrue(all(r["match"]["score"] == 1 for r in rows))
                self.assertEqual(self.ids(q, birth="1881"), ["@TEST53@"])
        for q in ("Alexander", "Fictoria"):
            self.assertIn("@TEST53@", self.ids(q))

    def test_registered_names(self):
        for q in ("De Vos Alex", "Lex De Vos", "Example Sasha"):
            self.assertEqual(self.ids(q), ["@TEST53@"])
        for q in ("Van der Meer Bakker, Jose Marie", "Bakker Meer Marie José Van der",
                  "Van den Berg Anna"):
            self.assertEqual(self.ids(q), ["@B@"])
        for q in ("@V@", "Anna Bakker", "Xylophonia Unknown", "///"):
            self.assertEqual(self.ids(q, fuzzy=.1), [])

    def test_fuzzy_rank_and_privacy(self):
        # Strict privacy must be tested independently of prior GUI launches.
        profile = self.enterContext(TemporaryDirectory())
        self.enterContext(patch.dict(os.environ, LOCALAPPDATA=profile))
        privacy.save(privacy.Policy("strict"))
        q = "Fictoria Alexander"
        expected = ["@A@", "@TEST53@", "@C@"]
        self.assertEqual(self.ids(q, fuzzy=.1), expected)
        self.assertNotIn("@V@", self.ids("Fictoria", fuzzy=.1))
        self.assertEqual(self.ids(q, fuzzy=.99), expected[:2])
        self.assertEqual(self.ids(q, fuzzy=.1, limit=1), expected[:1])
        page = View(self.c, living=True).read("person_search", query=q, fuzzy=.1)
        self.assertEqual([r["id"] for r in page["items"]], expected)
        self.assertFalse(View(self.c).read("person_search", query=q)["items"])
