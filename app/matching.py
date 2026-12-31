"""Bounded candidate retrieval and evidence scoring."""

from .i18n import legacy
from .work_progress import report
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
    legacy('matching.name_only'): 12,
    legacy('matching.birth_conflict'): 35,
    legacy('matching.baptism_conflict'): 45,
    legacy('matching.parent_conflict'): 40,
    legacy('matching.lifespan_conflict'): 65,
    legacy('matching.baptism_agreement'): 12,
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


def profiles(rs, settings, *, include=None):
    from .check import span, limits

    d = dictionary(settings)

    def baptism(record):
        dates = set(record.dates("BAPM")) | set(record.dates("CHR"))
        return span(dates.pop()) if len(dates) == 1 else None

    people = {}
    relations = defaultdict(lambda: [set(), set(), set()])
    for count, f in enumerate(rs):
        if count % 1024 == 0:
            report("task.profiles", count, len(rs))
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
        if i % 512 == 0:
            report("task.profiles", i, len(rs))
        if include is not None and i not in include:
            continue
        if r[0].tag != "INDI":
            continue
        usable = [(x, norm(x)) for x in r.all("NAME")]
        names = {value for _, value in usable if value}
        if not names:
            continue
        a = next(x for x, value in usable if value)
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
            baptism(r),
            any(len(list(r.dates(k))) > 1 for k in ("BIRT", "DEAT")),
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
    for k in range(6, 14):
        if a[k] and b[k]:
            if a[k] & b[k]:
                add(k + 1)
            elif k in (6, 7, 8):
                add(k + 1, -0.55)
    if not a[4] and not b[4] and a[14] and a[14] == b[14]:
        if a[14][0] == a[14][1] and not a[14][2]:
            add(20)
    # A shared occupation or source collection alone is weak support.
    if not any(value > 0 and key not in (keys[12], keys[14]) for key, value in notes[1:]):
        # A common register and trade together must not undo the name-only penalty.
        weak = sum(value > 0 and key in (keys[12], keys[14]) for key, value in notes)
        add(15, -1.5 if weak == 2 else -1)

    def exact(d):
        return d and not d[2] and d[0] == d[1]

    x, y = a[4], b[4]
    unambiguous = not (a[15] or b[15])
    if unambiguous and exact(x) and exact(y) and abs((x[0] - y[0]).days) > 30:
        add(16, -1)
    if unambiguous and not x and not y and a[8] & b[8]:
        u, v = a[14], b[14]
        if exact(u) and exact(v) and abs((u[0] - v[0]).days) > 30:
            add(17, -1)
    if len(a[8]) == len(b[8]) == 2 and a[8].isdisjoint(b[8]):
        add(18, -1)
    # Even year-only intervals can establish a strict separation. A baptism
    # after a death alone cannot establish that the other birth was later.
    # Internally impossible dates cannot establish separate lifetimes.
    inconsistent = any(birth and death and death[1] < birth[0]
                       for birth, death in ((x, a[5]), (y, b[5])))
    if unambiguous and not inconsistent and any(
        death and birth and not death[2] and not birth[2] and death[1] < birth[0]
        for death, birth in ((a[5], y), (b[5], x))
    ):
        add(19, -1)
    return max(0, min(100, sum(v for _, v in notes))), notes


def candidates(data, settings):
    index = defaultdict(lambda: deque(maxlen=32))
    for count, (i, a) in enumerate(data.items()):
        if count % 128 == 0:
            report("task.match", count, len(data))
        name = a[3]
        year = a[4][0].year if a[4] else None
        blocks = [("name", x) for x in sorted(a[2])] + [("variant", name)]
        # Keep precise dates searchable even after common-name queues fill.
        for tag, date in (("birth", a[4]), ("death", a[5]), ("baptism", a[14])):
            if date and not date[2] and date[0] == date[1]:
                blocks.append((tag, name, date[0]))
        if name and not re.search(r"\d", name):
            blocks.extend(
                [
                    ("surname", name.split()[-1], name[:1]),
                    ("given", name.split()[0], name.split()[-1][:2]),
                ]
            )
        if year and name and not re.search(r"\d", name):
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
