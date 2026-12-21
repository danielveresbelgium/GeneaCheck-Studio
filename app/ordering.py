"""Display keys only. Never reorder Tree.roots or a record's children."""

import unicodedata, re


def fold(text):
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFKD", text.casefold())
            if not unicodedata.combining(c)
        ).split()
    )


def person(n):
    if n is None or n.tag != "INDI":
        return 1, "", "", ""
    entry = n.get("NAME")
    if not entry:
        return 1, "", "", ""
    pieces = entry.value.split("/")
    given = entry.val("GIVN") or pieces[0]
    surname = pieces[1] if len(pieces) > 1 else entry.val("SURN")
    prefix = entry.val("SPFX")
    if prefix and not fold(surname).startswith(fold(prefix) + " "):
        surname = prefix + " " + surname
    if not surname and not entry.val("GIVN") and len(pieces) == 1:
        given, _, surname = given.strip().rpartition(" ")
    full = fold(given + " " + surname)
    if full in ("", "unknown", "onbekend", "n.n.", "nn", "unnamed") or not any(
        c.isalpha() for c in full
    ):
        return 1, "", "", ""
    return 0, fold(surname) or fold(given), fold(given), full


def key(tree, n):
    if n.tag == "INDI":
        return person(n)
    if n.tag == "FAM":
        partners = [
            person(tree.find(x.value)) for x in n.kids if x.tag in ("HUSB", "WIFE")
        ]
        return tuple(([x for x in partners if not x[0]] + [person(None)] * 2)[:2])
    return fold(n.val("TITL") or n.val("NAME"))


def ordered(tree, kind=None):
    if kind:
        return sorted(tree.kind(kind), key=lambda r: key(tree, r))
    return sorted(tree.roots, key=lambda r: (r.tag, key(tree, r)))
