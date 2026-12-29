"""Detached family deletion and advanced record validation."""
from types import SimpleNamespace
from .core import parse, replace
from .tree import Tree
from .merge import critical
from .check import check
from .i18n import reference
from .archive import workspace

ROLES = ("HUSB", "WIFE", "CHIL")
LINKS = ("FAMC", "FAMS")


def validate(p, text):
    records = parse(text)
    errors = critical(records, check(records, p.settings)) - critical(p.rs, p.results)
    if errors:
        raise ValueError(" · ".join(map(str, next(iter(errors)))))
    return text


def deletion(p, fid):
    tree = Tree(p)
    family = tree.find(fid)
    if not fid or not family or family.tag != "FAM":
        raise ValueError(reference("tree.the_family_needs_a_unique_reference"))
    tree.roots.remove(family)
    details = [p.rs[family.i].raw()]
    for root in tree.roots:
        for owner in list(root.walk()):
            for node in owner.kids[:]:
                if node.value != fid:
                    continue
                if root.tag != "INDI" or node.tag not in LINKS:
                    raise ValueError(root.id + " · " + node.tag + " " + fid)
                details.append(root.id + "\n" + "\n".join(x.line.body for x in node.walk()))
                owner.kids.remove(node)
    marks = dict(p.marks)
    if "_research" in marks:
        data = workspace(marks)
        for doc in data["documents"].values():
            if fid in doc.get("links", []):
                details.append(str(doc))
                from .references import detach
                detach(doc, fid, None, p.head, "documents")
                doc["links"] = [x for x in doc["links"] if x != fid]
        for group in ("tasks", "evidence"):
            for item in data[group].values():
                target = item.get("target", "")
                if target.split("/")[0] == fid:
                    details.append(str(item))
                    if "/" not in target:
                        from .references import detach
                        detach(item, target, None, p.head, group)
        marks["_research"] = data
    text = tree.text()
    if any(l.value == fid for r in parse(text) for l in r):
        raise ValueError(reference("merge.unresolved_reference") + " " + fid)
    return validate(p, text), marks, "\n".join(details)


def edited(p, index, lines, role):
    header = p.rs[index][0]
    if (lines[0].level, lines[0].id, lines[0].tag) != (0, header.id, header.tag) or (
        header.tag in ("INDI", "FAM", "HEAD", "TRLR") and lines[0].body != header.body
    ):
        raise ValueError(reference("widgets.record_boundary"))
    if header.tag == "HEAD":
        for tag in ("GEDC", "VERS", "CHAR"):
            if any(l.tag == tag for l in p.rs[index]) and not any(l.tag == tag for l in lines):
                raise ValueError(tag + " · " + reference("widgets.record_boundary"))
    original_pairs = {(id(a), id(b)) for a,b in zip(p.rs[index], p.rs[index][1:])}
    for j, line in enumerate(lines[1:], 1):
        if (id(lines[j-1]), id(line)) in original_pairs:
            continue
        if line.id or not 1 <= line.level <= lines[j-1].level + 1 or "\0" in line.body:
            raise ValueError(reference("widgets.record_boundary") + f" ({j+1})")
    text = replace(p.rs, index, "".join(l.raw for l in lines))
    if text == p.s:
        return text
    tree = Tree(p)
    old = tree.roots[index]
    new = Tree(SimpleNamespace(rs=parse(text))).roots[index]
    def links(r, tags):
        return [(n.tag, n.value, None) for n in r.kids if n.tag in tags]
    existing = {id(l) for l in p.rs[index]}
    for n, line in zip(list(new.walk())[1:], lines[1:]):
        if id(line) in existing:
            continue
        if n.tag in ROLES + LINKS and n in new.kids and (
            (n.tag in ROLES and new.tag != "FAM") or (n.tag in LINKS and new.tag != "INDI")
        ):
            raise ValueError(n.tag + " · " + new.tag)
        if n.tag in ROLES + LINKS and n not in new.kids and not (n.tag == "FAMC" and new.tag == "INDI"):
            raise ValueError(n.tag + " · " + reference("widgets.record_boundary"))
        if n.tag in ("SOUR", "OBJE", "NOTE", "REPO", "FAMC") and n.value.startswith("@") and n.value.endswith("@"):
            ref = tree.find(n.value)
            if not ref or ref.tag != ("FAM" if n.tag == "FAMC" else n.tag):
                raise ValueError(n.tag + " · " + n.value)
    if old.tag == "FAM" and links(old, ROLES) != links(new, ROLES):
        tree.family(old, links(new, ROLES))
    if old.tag == "INDI" and links(old, LINKS) != links(new, LINKS):
        before, after = links(old, LINKS), links(new, LINKS)
        if not old.id or tree.find(old.id) != old or len(set(after)) != len(after):
            raise ValueError(reference("tree.review_repeated_family_links_first"))
        for fid in dict.fromkeys(x for _, x, _ in before + after):
            f = tree.find(fid)
            if not f or f.tag != "FAM":
                raise ValueError("FAM · " + fid)
            wanted = [k for k, x, _ in after if x == fid]
            people = [(k,x,v) for k,x,v in links(f, ROLES) if x != old.id]
            for k in wanted:
                partner = next((r for r,x,_ in links(f, ROLES) if x == old.id and r != "CHIL"), None)
                people.append(("CHIL" if k == "FAMC" else partner or role(f), old.id, None))
            tree.family(f, people)
    tree.roots[index] = new
    return validate(p, tree.text())
