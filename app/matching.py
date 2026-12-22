"""Bounded candidate retrieval and evidence scoring."""

from .i18n import legacy
import re, unicodedata
from collections import defaultdict, deque
from difflib import SequenceMatcher

weights = {
    legacy('matching.exact_name'): 44,
    legacy('matching.normalized_name'): 40,
    legacy('discoveries.alternative_name'): 38,
    legacy('matching.name_variant'): 28,
    legacy('matching.similar_spelling'): 24,
    legacy('matching.birth_dates'): 24,
    legacy('matching.death_dates'): 15,
    legacy('matching.birthplaces'): 9,
    legacy('matching.death_places'): 7,
    legacy('assistant.parents'): 15,
    "Partners": 12,
    legacy('assistant.children'): 10,
    legacy('matching.occupations'): 5,
    legacy('matching.residences'): 6,
    legacy('nav.sources'): 5,
}
variants = "John Johannes Jan Johan Jean Johann\nElizabeth Elisabeth Liz Eliza Els\nMary Maria Marie\nWilliam Willem Wilhelm Guillaume\nKatherine Catherine Catharina Katrina\nJames Jacob Jacques\nPieter Peter Pierre"


def norm(s):
    return " ".join(
        re.findall(
            r"\w+",
            "".join(
                c
                for c in unicodedata.normalize("NFKD", s.casefold())
                if not unicodedata.combining(c)
            ),
        )
    )


def dictionary(settings):
    return {
        word: line.split()[0]
        for line in map(norm, settings.get("variants", variants).splitlines())
        for word in line.split()
    }


def canonical(s, d):
    parts = norm(s).split()
    if not parts:
        return ""
    parts[0] = d.get(parts[0], parts[0])
    return (
        " ".join(parts)
        .replace("ij", "y")
        .replace("ck", "k")
        .replace("sch", "sh")
        .replace("dt", "t")
    )


def profiles(rs, settings):
    from .check import span, limits

    d = dictionary(settings)
    people = {}
    relations = defaultdict(lambda: [set(), set(), set()])
    for f in rs:
        if f[0].tag != "FAM":
            continue
        parents = set(f.all("HUSB") + f.all("WIFE"))
        children = set(f.all("CHIL"))
        for x in parents:
            relations[x][1].update(parents - {x})
            relations[x][2].update(children)
        for x in children:
            relations[x][0].update(parents)
    for i, r in enumerate(rs):
        if r[0].tag != "INDI" or not r.get("NAME").strip(" /"):
            continue
        a = r.get("NAME")
        names = {norm(x) for x in r.all("NAME") if norm(x)}
        if not names:
            continue
        places = defaultdict(set)
        sources = set()
        tag = ""
        for l in r:
            if l.level == 1:
                tag = l.tag
            if l.tag == "PLAC" and l.value:
                places[tag].add(norm(l.value))
            if l.tag == "SOUR" and l.value:
                sources.add(l.value)
        dates = [
            span(r.date(k), settings.get(list(limits)[5], 3)) for k in ("BIRT", "DEAT")
        ]
        people[i] = [
            a,
            norm(a),
            names,
            canonical(a, d),
            *dates,
            places["BIRT"],
            places["DEAT"],
            *relations[r[0].id],
            set(map(norm, r.all("OCCU"))) - {""},
            places["RESI"] | set(filter(None, map(norm, r.all("RESI")))),
            sources,
        ]
    return people


def score(a, b, settings):
    w = weights | settings.get("weights", {})
    keys = list(weights)
    notes = []

    def add(i, f=1):
        k = keys[i]
        notes.append((k, round(w[k] * f)))

    if a[0] == b[0]:
        add(0)
    elif a[1] == b[1]:
        add(1)
    elif a[2] & b[2]:
        add(2)
    elif a[3] == b[3]:
        add(3)
    else:
        # Numeric suffixes (e.g. numbered placeholder names) distinguish entries.
        if re.findall(r"\d+", a[3]) != re.findall(r"\d+", b[3]):
            return 0, []
        ratio = SequenceMatcher(None, a[3][:120], b[3][:120]).ratio()
        if ratio < 0.80:
            return 0, []
        add(4, ratio)
    for k in (4, 5):
        x, y = a[k], b[k]
        if x and y:
            gap = (max(x[0], y[0]) - min(x[1], y[1])).days
            add(
                k + 1,
                (0.7 if x[2] or y[2] else 1)
                if gap <= 0
                else (-1.6 if gap > 730 else -0.4),
            )
    for k in range(6, len(a)):
        if a[k] and b[k]:
            if a[k] & b[k]:
                add(k + 1)
            elif k in (6, 7, 8):
                add(k + 1, -0.55)
    return max(0, min(100, sum(v for _, v in notes))), notes


def candidates(data, settings):
    index = defaultdict(lambda: deque(maxlen=32))
    for i, a in data.items():
        name = a[3]
        year = a[4][0].year if a[4] else None
        blocks = [("name", x) for x in sorted(a[2])] + [("variant", name)]
        if not re.search(r"\d", name):
            blocks.extend(
                [
                    ("surname", name.split()[-1], name[:1]),
                    ("given", name.split()[0], name.split()[-1][:2]),
                ]
            )
        if year and not re.search(r"\d", name):
            parts = name.split()
            blocks.extend(
                [
                    ("year", year, parts[-1], name[:1]),
                    ("end", year, parts[0], parts[-1][:2]),
                ]
            )
        blocks.extend(("family", x, name[:2]) for x in sorted(a[8] | a[9])[:4])
        seen = set()
        for block in blocks:
            for j in index[block]:
                if j in seen:
                    continue
                seen.add(j)
                value, reasons = score(a, data[j], settings)
                if value >= settings.get("threshold", 38):
                    yield i, j, value, reasons
            index[block].append(i)
