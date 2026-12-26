from .i18n import reference
from collections import Counter
import re
from .tree import Tree, date_input
from .network import insert
from .check import check
from .core import parse

roles = ("HUSB", "WIFE", "CHIL")


def members(f):
    return [(n.tag, n.value, None) for n in f.kids if n.tag in roles]


def require(ok):
    if not ok:
        raise ValueError(
            reference('expansion.check_your_selection_and_existing_family_links')
        )


def person(tree, data):
    if isinstance(data, str):
        n = tree.find(data)
        require(n and n.tag == "INDI" and re.fullmatch(r"@[^@\s]+@", data))
        return n
    n = insert(tree, "INDI")
    first, last = data.get("first", ""), data.get("last", "")
    if first or last:
        n.add("NAME", f"{first} /{last}/".strip())
    for alt in data.get("alt", "").split(";"):
        if alt.strip():
            n.add("NAME", alt.strip())
    for k in ("SEX", "OCCU", "NOTE"):
        if data.get(k):
            n.add(k, data[k])
    if data.get("RESI"):
        n.add("RESI").add("PLAC", data["RESI"])
    for k in ("BIRT", "BAPM", "DEAT", "BURI"):
        event(n, k, data)
    for x in data.get("sources", []):
        require(tree.find(x) and tree.find(x).tag == "SOUR")
        n.add("SOUR", x)
    return n


def event(n, k, data):
    date, place = data.get(k, ""), data.get(k + "place", "")
    if date or place or data.get(k + "yes"):
        e = n.add(k, "" if date or place else "Y")
        e.put("DATE", date_input(date))
        e.put("PLAC", place)


def propose(p, rel, anchor="", family="", people=(), slot="HUSB", ped="", events=None):
    tr = Tree(p)
    ids = [person(tr, d).id for d in people]
    if not rel:
        return tr, ids[0]
    shared = family[5:] if rel == "sibling" and family.startswith("half:") else ""
    if shared:
        family = ""
    f = tr.find(family) if family else insert(tr, "FAM")
    require(f and f.tag == "FAM")
    links = members(f)
    if shared:
        parent = person(tr, shared)
        shared_role = next(
            (
                k
                for a in tr.kind("FAM")
                if any(v.value == anchor for v in a.all("CHIL"))
                for k in roles[:2]
                if a.val(k) == shared
            ),
            None,
        )
        require(shared_role)
        links.append((shared_role, parent.id, None))
    if rel == "child" and family and not anchor:
        require(not any(k != "CHIL" for k, _, _ in links))
        links.append(("CHIL", ids[0], ped))
    elif rel == "family":
        links.extend(zip(roles, ids, [None, None]))
    else:
        person(tr, anchor)
        require(anchor not in ids)
        childside = rel in ("father", "mother", "parent", "parents", "sibling", "join")
        role = "CHIL" if childside else slot
        if not family or rel == "join":
            links.append(
                (role, anchor, ped if childside and rel != "sibling" else None)
            )
        else:
            require(
                any(x == anchor and (r == "CHIL") == childside for r, x, _ in links)
            )
            if childside and rel != "sibling" and ped:
                ref = next(
                    (v for v in tr.find(anchor).all("FAMC") if v.value == family), None
                )
                require(
                    ref
                    and not ref.val("PEDI")
                    or ref
                    and ref.val("PEDI").upper() == ped.upper()
                )
                links = [
                    (r, x, ped if x == anchor and not ref.val("PEDI") else None)
                    for r, x, _ in links
                ]
        if rel in ("child", "sibling"):
            links.append(("CHIL", ids[0], ped))
        elif rel == "parents":
            links.extend(zip(roles, ids, [None, None]))
        elif rel != "join":
            newrole = {"father": "HUSB", "mother": "WIFE"}.get(
                rel,
                roles[1 - roles.index(slot)] if rel in ("partner", "spouse") else slot,
            )
            links.append((newrole, ids[0], None))
    tr.family(f, links)
    if rel in ("partner", "spouse", "family", "parents", "father", "mother", "parent"):
        partners = [x for r, x, _ in links if r != "CHIL"]
        if len(partners) == 2 and any(
            a in partners and b in partners for a, b in tr.edges()
        ):
            raise ValueError(
                reference('expansion.a_parent_and_child_cannot_be_partners')
            )
    if events:
        for k in ("MARR", "DIV"):
            event(f, k, events)
        if events.get("sep"):
            e = f.add("EVEN")
            e.add("TYPE", "Separation")
            e.add("NOTE", events["sep"])
    return tr, f.id if rel == "family" else (ids or [anchor])[0]


def validate(tree):
    p = tree.p
    s = tree.text()
    return differences(p, s)


def differences(p, s):
    records = parse(s)

    def key(rs, r):
        return (rs[r[1]][0].id or rs[r[1]][0].tag, *r[2:4])

    old = Counter(key(p.rs, r) for r in p.results)
    warnings = []
    for r in check(records, p.settings):
        k = key(records, r)
        old[k] -= 1
        if old[k] < 0:
            if any(
                v in r[2].lower()
                for v in (
                    "reference",
                    "identifier",
                    "cycle",
                    "link",
                    "role",
                    "record",
                    "structure",
                    "expected pointer",
                    "missing id",
                    "duplicate id",
                )
            ):
                raise ValueError(r[2])
            if r[0] < 2 or r[2].startswith("Possible duplicate"):
                warnings.append(r)
    return s, warnings


def detach(tree, x, fid):
    f = tree.find(fid)
    require(f and any(v == x for _, v, _ in members(f)))
    tree.family(f, [l for l in members(f) if l[1] != x])


def erase(p, x):
    tree = Tree(p)
    n = tree.find(x) if isinstance(x, str) else None
    if not n or n.tag != "INDI" or not re.fullmatch(r"@[^@\s]+@", x):
        raise ValueError(f"INDI {x!r} · missing or ambiguous GEDCOM ID")
    who = f"{n.val('NAME')} {x}"
    blockers = []
    for r in tree.roots:
        if r is n:
            continue
        for v in r.walk():
            if v.value.strip() != x and not (v.tag in (*roles, "ASSO", "_ASSO", "ALIA", "ANCI", "DESI") and x in v.value):
                continue
            status = "GEDCOM pointer"
            if r.tag == "FAM" and v.tag in roles:
                back = "FAMC" if v.tag == "CHIL" else "FAMS"
                status = ("reciprocal" if any(a.value == r.id for a in n.all(back))
                          else f"missing {back}")
            blockers.append(f"{r.tag} {r.id} {r.val('NAME')} · {v.tag} -> {x} ({status})")
    for a in n.walk():
        if a.tag in ("FAMC", "FAMS"):
            f = tree.find(a.value)
            if not f or f.tag != "FAM" or not any(
                v == x and (k == "CHIL") == (a.tag == "FAMC")
                for k, v, _ in members(f)
            ):
                blockers.append(f"{a.tag} -> {a.value} (missing family or reciprocal role)")
    for key, data in [*p.research.items(), ("discoveries", p.marks.get("_discoveries", []))]:
        if x in str(data):
            blockers.append(f"{key} · {x} · " + reference('expansion.reassign_research_and_document_links_first'))
    if blockers:
        raise ValueError(who + "\n" + "\n".join(blockers))
    tree.roots.remove(n)
    tree.index.pop(x)
    return tree
