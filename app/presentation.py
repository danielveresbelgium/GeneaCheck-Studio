from .widgets import t
from .labels import events, states, severity, titles, explanations, pedigrees
from .check import span
import re



pages = [
    'nav.overview',
    'nav.people',
    'nav.families',
    'nav.findings',
    'nav.duplicates',
    'nav.sources',
    'nav.history',
    'nav.settings',
]
pages.append('nav.family_tree')

roles = {
    "HUSB": 'assistant.father_partner',
    "WIFE": 'assistant.mother_partner',
    "CHIL": 'discoveries.child',
}



def join(items, sep=" · "):
    return sep.join(x for x in items if x)


def name(tree, r):
    if not r:
        return t('presentation.unknown_person')
    if r.tag == "INDI":
        from .ordering import display
        return display(r.get("NAME")) or t(
            'presentation.unnamed_person'
        )
    if r.tag == "FAM":
        return join(
            [
                name(tree, member) if (member := tree.find(n.value)) and member.tag == "INDI" else n.value
                for n in r.kids
                if n.tag in ("HUSB", "WIFE")
            ],
            " & ",
        ) or t('presentation.family_without_named_partners')
    return (
        r.val("TITL")
        or r.val("NAME")
        or r.value
        or t('presentation.family_tree_information')
    )


def event(r, k):
    return join(
        [
            join(
                [
                    n.value if n.value != "Y" else "",
                    n.val("TYPE"),
                    n.val("DATE"),
                    n.val("PLAC"),
                ],
                ", ",
            )
            for n in r.all(k)
        ],
        " / ",
    )


def sources(tree, r, tag="SOUR"):
    out = []
    for n in r.walk():
        if n.tag != tag:
            continue
        ref = tree.find(n.value)
        val = name(tree, ref) if ref else n.value
        if tag == "OBJE":
            val = (
                join([x.value for x in (ref or n).walk() if x.tag in ("TITL", "FILE")])
                or val
            )
        if tag == "NOTE" and ref:
            val = ref.value
        if val.startswith("@"):
            val = t('presentation.unlinked_item')
        out.append(
            join(
                [val, n.val("PAGE")]
                + [x.value for x in (ref or n).kids if x.tag in ("CONT", "CONC")]
            )
        )
    return join(dict.fromkeys(out))


def relatives(tree, r):
    data = [[], [], [], []]
    for f in tree.kind("FAM"):
        partners = [f.val(k) for k in ("HUSB", "WIFE")]
        kids = [n.value for n in f.all("CHIL")]
        if r.id in kids:
            for j, x in enumerate(partners):
                if x:
                    data[j].append(name(tree, tree.find(x)))
        if r.id and r.id in partners:
            data[2].extend(
                name(tree, tree.find(x)) for x in partners if x and x != r.id
            )
            data[3].extend(name(tree, tree.find(x)) for x in kids)
    return [join(x, ", ") for x in data]


def facts(tree, r):
    return [
        name(tree, r),
        join(n.value.replace("/", "") for n in r.all("NAME")[1:]),
        event(r, "BIRT"),
        event(r, "DEAT"),
        *relatives(tree, r),
        sources(tree, r),
        sources(tree, r, "NOTE"),
    ]


factlabels = [
    'assistant.name',
    'presentation.alternative_names',
    'presentation.birth_place',
    'presentation.death_place',
    'discoveries.father',
    'discoveries.mother',
    "Partners",
    'assistant.children',
    'nav.sources',
    'archive.notes',
]




def title(item):
    return t(titles.get(item[2].split("|")[0], item[2]))


def related(tree, item):
    level, i, msg, detail, key = item
    r = tree.roots[i]
    group = [r]
    for x in re.findall(r"@[^@\s]+@", detail):
        group.extend(tree.index.get(x, []))
    for f in list(group):
        if f.tag == "FAM":
            focus = detail.split(" → ")
            if len(focus) == 2 and all(tree.find(x) for x in focus):
                continue
            group.extend(
                tree.find(n.value)
                for n in f.kids
                if n.tag in ("HUSB", "WIFE")
                or (
                    n.tag == "CHIL"
                    and not msg.startswith(("Marriage", "Young spouse", "Divorce"))
                )
            )
    return list(dict.fromkeys(n for n in group if n))


def describe(tree, item):
    level, i, msg, detail, key = item
    group = related(tree, item)
    kind = msg.split("|")[0]
    text = t(explanations[kind])
    pair = [tree.find(x) for x in detail.split(" → ")]
    if len(pair) == 2 and all(pair) and kind != "Ancestry cycle":
        a, b = pair
        text += f" {name(tree, a)} ({event(a, 'BIRT') or '—'}) → {name(tree, b)} ({event(b, 'BIRT') or '—'})."
        dates = [
            span(n.get("BIRT").val("DATE"), list(tree.p.settings.values())[-1])
            if n.get("BIRT")
            else None
            for n in pair
        ]
        if all(dates):
            x, y = dates
            if x[0].year > 1 and y[0].year > 1 and max(x[1].year, y[1].year) < 9999:
                low = round((y[0] - x[1]).days / 365.2425, 1)
                high = round((y[1] - x[0]).days / 365.2425, 1)
                text += (
                    " "
                    + t('presentation.estimated_parental_age')
                    + f" ≈ {low:g}"
                    + (f" … {high:g}" if high != low else "")
                    + t('presentation.years')
                )
    elif kind == "Check date or calendar manually":
        text += " " + detail.split("DATE ")[-1]
    elif tree.find(detail):
        text += " " + name(tree, tree.find(detail))
    people = join([name(tree, n) for n in group if n.tag == "INDI"], ", ") or name(
        tree, group[0]
    )
    dates = join(
        [
            join(
                [
                    t(events[k]) + " " + event(n, k)
                    for k in ("BIRT", "DEAT", "BURI", "MARR", "DIV")
                    if event(n, k)
                ]
            )
            for n in group
        ],
        "  /  ",
    )
    return people, text, dates

