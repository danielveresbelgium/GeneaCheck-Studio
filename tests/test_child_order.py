import unittest
from types import SimpleNamespace

from app.core import parse
from app.kinship import layout
from app.network import Network
from app.tree import Tree


class ChildOrder(unittest.TestCase):
    def order(self, dates, *, mode=2, extra="", **options):
        records = ["0 @P@ INDI", "0 @F@ FAM", "1 HUSB @P@"]
        records.extend(f"1 CHIL @{key}@" for key in dates)
        for key, value in reversed(list(dates.items())):
            records.append(f"0 @{key}@ INDI")
            if value.startswith(("1 CHR", "1 BAPM")):
                records.append(value)
            elif value:
                records.append("1 BIRT\n2 DATE " + value)
        tree = Tree(SimpleNamespace(rs=parse("\n".join(records) + "\n" + extra), results=[]))
        original = tree.text()
        levels, links = Network(tree).visible(0, mode, 3)
        coords, _ = layout(levels, links, tree, **options)
        self.assertEqual(tree.text(), original)
        return "".join(sorted(dates, key=lambda key: coords[tree.find(f"@{key}@").i][0]))

    def test_partial_and_equal_dates(self):
        dates = dict(Z="2 MAY 1900", Y="MAY 1900", X="1 MAY 1900",
                     W="1900", V="1 JAN 1900", U="ABT 1899")
        for mode in (0, 2, 3):
            with self.subTest(mode=mode):
                self.assertEqual(self.order(dates, mode=mode), "UWVYXZ")

    def test_unknown_invalid_and_conflicting(self):
        dates = dict(Z="", Y="31 FEB 1890", X="1880\n1 BIRT\n2 DATE 1881",
                     W="1870\n2 DATE 1871", V="1 BAPM\n2 DATE 1860", U="1900")
        self.assertEqual(self.order(dates), "UZYXWV")

    def test_baptism_is_never_a_fallback(self):
        dates = dict(A="1 CHR\n2 DATE 1850", B="1 BAPM\n2 DATE 1840", C="1900")
        self.assertEqual(self.order(dates), "CAB")

    def test_full_dates_and_repeated_identical_birth(self):
        dates = dict(A="28 FEB 1900", B="27 FEB 1900\n1 BIRT\n2 DATE 27 FEB 1900")
        self.assertEqual(self.order(dates), "BA")

    def test_partner_does_not_move_younger_child_first(self):
        partner = "0 @S@ INDI\n0 @G@ FAM\n1 HUSB @A@\n1 WIFE @S@\n"
        self.assertEqual(self.order(dict(A="1901", B="1900"), mode=3, extra=partner), "BA")

    def test_export_privacy(self):
        dates = dict(A="DEC 1900", B="JAN 1900", C="1890", D="1899")
        self.assertEqual(self.order(dates, sensitive={3}, years=True), "DABC")
