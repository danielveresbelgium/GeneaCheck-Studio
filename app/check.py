from .i18n import legacy
import datetime
import hashlib
import re
from collections import defaultdict
from graphlib import CycleError, TopologicalSorter

limits = {
    legacy('check.max_age'): 110,
    legacy('check.min_marriage_age'): 14,
    legacy('check.min_parent_age'): 12,
    legacy('check.max_maternal_age'): 55,
    legacy('check.posthumous_days'): 310,
    legacy('check.estimate_years'): 3,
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
    from .work_progress import report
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
        flag(0, 0, legacy('check.missing_head'))
    if rs[-1][0].tag != "TRLR":
        flag(len(rs) - 1, 0, legacy('check.missing_trlr'))
    if not any(l.tag == "VERS" and l.value.startswith(("5.5", "7.0")) for l in rs[0]):
        flag(0, 1, legacy('check.check_version'))
    for i, r in enumerate(rs):
        if i % 512 == 0:
            report("task.check", i, len(rs))
        h = r[0]
        if h.id:
            ids[h.id].append(i)
        elif h.tag in ("INDI", "FAM", "SOUR", "OBJE", "REPO"):
            flag(i, 0, legacy('check.missing_id'))
        prev = -1
        for l in r:
            if (
                l.level < 0
                or l.level > prev + 1
                or (l.level and l.id)
                or (l.tag == "HEAD" and i)
                or (l.tag == "TRLR" and i != len(rs) - 1)
            ):
                flag(i, 0, legacy('check.structure'), l.n)
            prev = l.level
            if l.tag == "DATE" and not span(l.value, pad):
                flag(
                    i,
                    3,
                    legacy('check.check_date_or_calendar_manually'),
                    l.body,
                )
    for x, group in ids.items():
        if len(group) > 1:
            for i in group:
                flag(i, 0, legacy('check.duplicate_id'), x)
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
        if i % 512 == 0:
            report("task.check", i, len(rs))
        h = r[0]
        context = ""
        for l in r[1:]:
            x = l.value
            if x == "@VOID@":
                flag(i, 2, legacy('check.empty_reference'), l.tag)
                continue
            if re.fullmatch(r"@[^@\s]+@", x):
                j = lookup(x)
                if j is None or roles.get(l.tag, rs[j][0].tag) != rs[j][0].tag:
                    flag(
                        i,
                        0,
                        legacy('check.invalid_or_ambiguous_reference'),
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
                            legacy('check.missing_reciprocal_link'),
                            l.body,
                        )
            elif l.tag in ("HUSB", "WIFE", "CHIL", "FAMC", "FAMS") and (
                x or l.level == 1
            ):
                flag(i, 0, legacy('check.expected_pointer'), l.body)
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
                        legacy('check.repeated_family_link'),
                        role + " " + x,
                    )
        if h.tag not in ("INDI", "FAM"):
            continue
        if not any(l.tag == "SOUR" and l.value for l in r):
            flag(i, 2, legacy('check.no_citation'))
        for tag in ("BIRT", "DEAT", "MARR", "DIV"):
            dates = [span(v, pad) for v in r.dates(tag)]
            dates = [v for v in dates if v]
            if dates and max(v[0] for v in dates) > min(v[1] for v in dates):
                flag(i, 1, legacy('check.conflicting_dates'), tag)
        if h.tag == "INDI":
            b, d = time(i, "BIRT"), time(i, "DEAT")
            compare(i, b, d, legacy('check.born_after_death'))
            compare(
                i, d, b, legacy('check.high_age'), days=int(old * 365.25), soft=True
            )
            compare(
                i, d, time(i, "BURI"), legacy('check.burial_before_death')
            )
            name = " ".join(r.label().casefold().split())
            if name:
                names[name].append((i, b))
            else:
                flag(i, 2, legacy('check.missing_name'))
            continue
        wedding = time(i, "MARR")
        compare(
            i,
            wedding,
            time(i, "DIV"),
            legacy('check.divorce_before_marriage'),
        )
        members = r.all("HUSB") + r.all("WIFE") + r.all("CHIL")
        if len(set(members)) != len(members) or any(
            len(r.all(k)) > 1 for k in ["HUSB", "WIFE"]
        ):
            flag(i, 0, legacy('check.conflicting_roles'))
        context = "".join(rs[lookup(x)].raw() for x in members if lookup(x) != None)
        for role in ["HUSB", "WIFE"]:
            for x in r.all(role):
                p = lookup(x)
                if p is None:
                    continue
                b, d = time(p, "BIRT"), time(p, "DEAT")
                compare(
                    i, b, wedding, legacy('check.marriage_before_birth'), x
                )
                compare(
                    i,
                    wedding,
                    d,
                    legacy('check.marriage_after_death'),
                    x,
                    soft=True,
                )

                def too_young(event, limit):
                    return (
                        b and event and 0 <= (event[1] - b[0]).days < limit * 365.2425
                    )

                if too_young(wedding, mar):
                    flag(i, 1, legacy('check.young_spouse'), x)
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
                        legacy('check.parent_born_later'),
                        pair,
                        soft=True,
                    )
                    if too_young(born, young):
                        flag(i, 1, legacy('check.young_parent'), pair)
                    if role == "WIFE":
                        compare(
                            i,
                            born,
                            b,
                            legacy('check.maternal_age'),
                            pair,
                            int(mother * 365.25),
                            True,
                        )
                    compare(
                        i,
                        born,
                        d,
                        legacy('check.birth_after_parental_death'),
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
                    legacy('check.ancestry_cycle'),
                    " → ".join(rs[k][0].id for k in cycle),
                )
            graph[cycle[1]].discard(cycle[0])
    from .matching import candidates, profiles

    for i, j, _, _ in candidates(profiles(rs, settings), settings):
        flag(i, 1, legacy('check.possible_duplicate'), rs[j][0].id)
    seen = {}
    for i, r in enumerate(rs):
        if r[0].tag != "FAM":
            continue
        group = tuple(sorted(r.all("HUSB") + r.all("WIFE")))
        if len(group) < 2:
            continue
        if group in seen:
            flag(i, 1, legacy('check.similar_families'), seen[group])
        seen[group] = r[0].id
    report("task.finish")
    return sorted(out)
