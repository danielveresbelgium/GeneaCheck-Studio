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


def name_text(value):
    return fold(value.replace("/", " ").replace(",", " "))


def registered_names(n):
    for entry in n.all("NAME"):
        surname, given = parts(entry)
        yield given + " " + surname
        yield surname + " " + given
        yield entry.value
        for nick in entry.all("NICK"):
            yield nick.value
            yield nick.value + " " + surname
        for tag in ("FONE", "ROMN", "TRAN"):
            for variant in entry.all(tag):
                yield variant.value
    for alias in n.all("ALIA"):
        if not alias.value.strip().startswith("@"):
            yield alias.value


def fuzzy_score(query, candidate):
    """Allow one spelling error, requiring all other words to agree."""
    from collections import Counter
    from difflib import SequenceMatcher

    missing = Counter(query) - Counter(candidate)
    if missing.total() != 1:
        return 0
    word = next(iter(missing))
    if len(word) < 4 or len(word) > 128:
        return 0
    return max((
        SequenceMatcher(None, word, other, autojunk=False).ratio()
        for other in (Counter(candidate) - Counter(query))
        if 4 <= len(other) <= 128 and abs(len(word) - len(other)) <= 2
    ), default=0)


def historical(n, query, fuzzy=0):
    from collections import Counter

    q = name_text(query)
    if not q:
        return None
    values = {name_text(v) for v in registered_names(n) if v}
    words = sorted(q.split())
    if q in values or any(words == sorted(v.split()) for v in values):
        return dict(reason="normalized", score=1)
    if any(q in v for v in values):
        return dict(reason="substring", score=0.95)
    wanted = Counter(tokens(q))
    if not wanted:
        return None
    if any(wanted <= Counter(tokens(v)) for v in values):
        return dict(reason="historical tokens", score=0.88)
    if fuzzy:
        score = max((fuzzy_score(words, v.split()) for v in values), default=0)
        if score >= max(0.8, fuzzy):
            return dict(reason="fuzzy", score=round(score, 3))
