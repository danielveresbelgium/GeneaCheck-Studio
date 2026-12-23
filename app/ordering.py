"""Display keys only. Never reorder Tree.roots or a record's children."""

import unicodedata


def fold(text):
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFKD", text.casefold())
            if not unicodedata.combining(c)
        ).split()
    )


def parts(entry):
    if not entry:
        return "", ""
    pieces = entry.value.split("/")
    surname = (pieces[1].strip() if len(pieces) > 1 else "") or entry.val(
        "SURN"
    ).strip()
    prefix = entry.val("SPFX").strip()
    given = entry.val("GIVN").strip() or pieces[0].strip()
    if len(pieces) == 1 and surname and not entry.val("GIVN"):
        given = given.removesuffix(surname).strip().removesuffix(prefix).strip()
    if prefix and not (fold(surname) + " ").startswith(fold(prefix) + " "):
        surname = (prefix + " " + surname).strip()
    suffix = (pieces[2].strip() if len(pieces) > 2 else "") or entry.val("NSFX")
    return surname, " ".join(filter(None, [given, suffix]))


def display(entry):
    return ", ".join(filter(None, parts(entry)))


def aliases(n):
    for entry in n.all("NAME"):
        surname, given = parts(entry)
        yield display(entry)
        yield given + " " + surname
        yield surname + " " + given
        yield entry.value.replace("/", "")


def person(n):
    if n is None or n.tag != "INDI":
        return 1, "", "", ""
    surname, given = parts(n.get("NAME"))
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


_VARIANTS = {
    token: group[0]
    for group in (
        ("gillis", "egidius", "aegidius", "gilles"),
        ("jan", "johannes", "joannes"),
        ("hubert", "hubertus"),
        ("vink", "vinck", "vincke"),
    )
    for token in group
}


def tokens(value):
    import re

    return [_VARIANTS.get(x, x) for x in re.findall(r"\w+", fold(value))]


def historical(n, query, fuzzy=0):
    from difflib import SequenceMatcher

    q = fold(query)
    values = (
        list(aliases(n))
        + [a.value for a in n.all("ALIA") if not a.value.startswith("@")]
        + [a.val("NICK") for a in n.all("NAME")]
    )
    if any(q == fold(v) for v in values):
        return dict(reason="normalized", score=1)
    if any(q in fold(v) for v in values):
        return dict(reason="substring", score=0.95)
    parts = tokens(query)
    if not parts:
        return None
    for v in values:
        words = tokens(v)
        if all(x in words for x in parts):
            return dict(reason="historical tokens", score=0.88)
    if fuzzy:
        score = max(
            (SequenceMatcher(None, q, fold(v)[:256]).ratio() for v in values), default=0
        )
        if score >= fuzzy:
            return dict(reason="fuzzy", score=round(score, 3))
