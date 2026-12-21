import datetime
import hashlib
import re
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter

limits = {
    "Max age|Maximale leeftijd": 110,
    "Min marriage age|Minimumleeftijd huwelijk": 14,
    "Min parent age|Minimumleeftijd ouder": 12,
    "Max maternal age|Maximale moederleeftijd": 55,
    "Posthumous days|Dagen postuum": 310,
    "Estimate ± years|Schatting ± jaren": 3,
}
months = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
D = datetime.date


def span(s, pad=3):
    s = s.upper().strip().removeprefix("@#DGREGORIAN@ ").removeprefix("GREGORIAN ")
    m = re.fullmatch(r"(?:BET (.+) AND |FROM (.+) TO )(.+)", s)
    if m:
        a, b = span(m[1] or m[2], pad), span(m[3], pad)
        if a and b and a[0] <= b[1]:
            return a[0], b[1], True
        return
    m = re.fullmatch(
        r"(?:(ABT|CAL|EST|BEF|AFT|FROM|TO) )?(?:(?:(\d{1,2}) )?([A-Z]{3}) )?(\d{3,4})",
        s,
    )
    if not m:
        return
    q, d, t, y = m.groups()
    try:
        y = int(y)
        mo = months.index(t) + 1 if t else 1
        a = D(y, mo, int(d or 1))
        b = (
            a
            if d
            else (
                D(y + int(mo == 12), mo % 12 + 1, 1) - datetime.timedelta(1)
                if t
                else D(y, 12, 31)
            )
        )
        if q in ("BEF", "TO"):
            return D.min, b, True
        if q in ("AFT", "FROM"):
            return a, D.max, True
        if q:
            return D(max(1, y - pad), 1, 1), D(min(9999, y + pad), 12, 31), True
        return a, b, False
    except ValueError:
        return


def check(rs, settings):
    old, mar, young, mother, delay, pad = [settings[k] for k in limits]
    out = []
    ids = defaultdict(list)
    names = defaultdict(list)
    graph = defaultdict(set)

    def flag(i, level, msg, detail=""):
        key = hashlib.sha256(
            str((i, rs[i].raw(), level, msg, detail, context)).encode()
        ).hexdigest()
        out.append((level, i, msg, str(detail), key))

    context = ""

    def lookup(x):
        return ids[x][0] if len(ids[x]) == 1 else None

    def time(i, t):
        vals = list(rs[i].dates(t))
        return span(vals[0], pad) if len(vals) == 1 else None

    def compare(i, a, b, msg, detail="", days=0, soft=False):
        if a and b and (a[0] - b[1]).days > days:
            flag(i, 1 if soft or a[2] or b[2] else 0, msg, detail)

    if rs[0][0].tag != "HEAD":
        flag(0, 0, "Missing HEAD|HEAD ontbreekt")
    if rs[-1][0].tag != "TRLR":
        flag(len(rs) - 1, 0, "Missing TRLR|TRLR ontbreekt")
    if not any(l.tag == "VERS" and l.value.startswith(("5.5", "7.0")) for l in rs[0]):
        flag(0, 1, "Check version|Controleer versie")
    for i, r in enumerate(rs):
        h = r[0]
        if h.id:
            ids[h.id].append(i)
        elif h.tag in ("INDI", "FAM", "SOUR", "OBJE", "REPO"):
            flag(i, 0, "Missing ID|ID ontbreekt")
        prev = -1
        for l in r:
            if (
                l.level < 0
                or l.level > prev + 1
                or (l.level and l.id)
                or (l.tag == "HEAD" and i)
                or (l.tag == "TRLR" and i != len(rs) - 1)
            ):
                flag(i, 0, "Structure|Structuur", l.n)
            prev = l.level
            if l.tag == "DATE" and not span(l.value, pad):
                flag(
                    i,
                    3,
                    "Check date or calendar manually|Controleer datum of kalender handmatig",
                    l.body,
                )
    for x, group in ids.items():
        if len(group) > 1:
            for i in group:
                flag(i, 0, "Duplicate ID|Dubbel ID", x)
    roles = {
        "HUSB": "INDI",
        "WIFE": "INDI",
        "CHIL": "INDI",
        "FAMC": "FAM",
        "FAMS": "FAM",
        "SOUR": "SOUR",
        "OBJE": "OBJE",
        "REPO": "REPO",
        "NOTE": "NOTE",
        "SNOTE": "SNOTE",
    }
    for i, r in enumerate(rs):
        h = r[0]
        context = ""
        for l in r[1:]:
            x = l.value
            if x == "@VOID@":
                flag(i, 2, "Empty reference|Lege verwijzing", l.tag)
                continue
            if re.fullmatch(r"@[^@\s]+@", x):
                j = lookup(x)
                if j is None or roles.get(l.tag, rs[j][0].tag) != rs[j][0].tag:
                    flag(
                        i,
                        0,
                        "Invalid or ambiguous reference|Ongeldige of dubbelzinnige verwijzing",
                        l.body,
                    )
                elif l.level == 1 and l.tag in ("HUSB", "WIFE", "CHIL", "FAMC", "FAMS"):
                    other = rs[j]
                    rev = {
                        "FAMC": ["CHIL"],
                        "FAMS": ["HUSB", "WIFE"],
                        "CHIL": ["FAMC"],
                    }.get(l.tag, ["FAMS"])
                    if not any(h.id in other.all(k) for k in rev):
                        flag(
                            i,
                            1,
                            "Missing reciprocal link|Terugverwijzing ontbreekt",
                            l.body,
                        )
            elif l.tag in ("HUSB", "WIFE", "CHIL", "FAMC", "FAMS") and (
                x or l.level == 1
            ):
                flag(i, 0, "Expected pointer|Verwijzing verwacht", l.body)
        from collections import Counter

        for role in (
            ("CHIL", "HUSB", "WIFE")
            if h.tag == "FAM"
            else ("FAMC", "FAMS")
            if h.tag == "INDI"
            else ()
        ):
            for x, count in Counter(r.all(role)).items():
                if count > 1:
                    flag(
                        i,
                        1,
                        "Repeated family link|Dubbele gezinskoppeling",
                        role + " " + x,
                    )
        if h.tag not in ("INDI", "FAM"):
            continue
        if not any(l.tag == "SOUR" and l.value for l in r):
            flag(i, 2, "No citation|Bron ontbreekt")
        for tag in ("BIRT", "DEAT", "MARR", "DIV"):
            dates = [span(v, pad) for v in r.dates(tag)]
            dates = [v for v in dates if v]
            if dates and max(v[0] for v in dates) > min(v[1] for v in dates):
                flag(i, 1, "Conflicting dates|Strijdige datums", tag)
        if h.tag == "INDI":
            b, d = time(i, "BIRT"), time(i, "DEAT")
            compare(i, b, d, "Born after death|Geboorte na overlijden")
            compare(
                i, d, b, "High age|Hoge leeftijd", days=int(old * 365.25), soft=True
            )
            compare(
                i, d, time(i, "BURI"), "Burial before death|Begrafenis voor overlijden"
            )
            name = " ".join(r.label().casefold().split())
            if name:
                names[name].append((i, b))
            else:
                flag(i, 2, "Missing name|Naam ontbreekt")
            continue
        wedding = time(i, "MARR")
        compare(
            i,
            wedding,
            time(i, "DIV"),
            "Divorce before marriage|Scheiding voor huwelijk",
        )
        members = r.all("HUSB") + r.all("WIFE") + r.all("CHIL")
        if len(set(members)) != len(members) or any(
            len(r.all(k)) > 1 for k in ["HUSB", "WIFE"]
        ):
            flag(i, 0, "Conflicting roles|Strijdige rollen")
        context = "".join(rs[lookup(x)].raw() for x in members if lookup(x) != None)
        for role in ["HUSB", "WIFE"]:
            for x in r.all(role):
                p = lookup(x)
                if p is None:
                    continue
                b, d = time(p, "BIRT"), time(p, "DEAT")
                compare(
                    i, b, wedding, "Marriage before birth|Huwelijk voor geboorte", x
                )
                compare(
                    i,
                    wedding,
                    d,
                    "Marriage after death|Huwelijk na overlijden",
                    x,
                    soft=True,
                )

                def too_young(event, limit):
                    return (
                        b and event and 0 <= (event[1] - b[0]).days < limit * 365.2425
                    )

                if too_young(wedding, mar):
                    flag(i, 1, "Young spouse|Jonge partner", x)
                for child in r.all("CHIL"):
                    c = lookup(child)
                    if c is None:
                        continue
                    graph[c].add(p)
                    born = time(c, "BIRT")
                    pair = x + " → " + child
                    compare(
                        i,
                        b,
                        born,
                        "Parent born later|Ouder later geboren",
                        pair,
                        soft=True,
                    )
                    if too_young(born, young):
                        flag(i, 1, "Young parent|Jonge ouder", pair)
                    if role == "WIFE":
                        compare(
                            i,
                            born,
                            b,
                            "Maternal age|Moederleeftijd",
                            pair,
                            int(mother * 365.25),
                            True,
                        )
                    compare(
                        i,
                        born,
                        d,
                        "Birth after parental death|Geboorte na overlijden ouder",
                        pair,
                        delay if role == "HUSB" else 0,
                        True,
                    )
    context = ""
    while graph:
        try:
            TopologicalSorter(graph).prepare()
            break
        except CycleError as e:
            cycle = e.args[1]
            for i in cycle[:-1]:
                flag(
                    i,
                    0,
                    "Ancestry cycle|Circulaire afstamming",
                    " → ".join(rs[k][0].id for k in cycle),
                )
            graph[cycle[1]].discard(cycle[0])
    from .matching import candidates, profiles

    for i, j, _, _ in candidates(profiles(rs, settings), settings):
        flag(i, 1, "Possible duplicate|Mogelijk dubbel", rs[j][0].id)
    seen = {}
    for i, r in enumerate(rs):
        if r[0].tag != "FAM":
            continue
        group = tuple(sorted(r.all("HUSB") + r.all("WIFE")))
        if len(group) < 2:
            continue
        if group in seen:
            flag(i, 1, "Similar families|Vergelijkbare gezinnen", seen[group])
        seen[group] = r[0].id
    return sorted(out)
