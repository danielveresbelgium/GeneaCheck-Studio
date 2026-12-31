from .i18n import reference
from collections import defaultdict, deque
from .tree import Tree, Node, date_input
from .core import Line, parse
from .check import check
import re


class Network:
    def __init__(self, tree):
        self.tree = tree
        self.edges = defaultdict(list)
        self.alerts = defaultdict(list)
        from .work_progress import report
        families = tree.kind("FAM")
        for count, f in enumerate(families):
            if count % 256 == 0:
                report("task.list", count, len(families))
            partners = [tree.find(n.value) for n in f.all("HUSB") + f.all("WIFE")]
            children = [tree.find(n.value) for n in f.all("CHIL")]
            for a in partners:
                if not a or a.tag != "INDI":
                    continue
                for b in partners:
                    if b and b != a and b.tag == "INDI":
                        self.edges[a.i].append((b.i, 0, "", f.i))
                for c in children:
                    if not c or c.tag != "INDI":
                        continue
                    kind = next(
                        (
                            x.val("PEDI").upper()
                            for x in c.all("FAMC")
                            if x.value == f.id
                        ),
                        "",
                    )
                    self.edges[a.i].append((c.i, 1, kind, f.i))
                    self.edges[c.i].append((a.i, -1, kind, f.i))
        for item in tree.p.results:
            if item[0] > 1:
                continue
            i = item[1]
            r = tree.roots[i]
            involved = {i}
            for ref in re.findall(r"@[^@\s]+@", item[3]):
                if tree.find(ref):
                    involved.add(tree.find(ref).i)
            if r.tag == "FAM" and len(involved) == 1:
                involved.update(
                    tree.find(n.value).i
                    for n in r.kids
                    if n.tag in ("HUSB", "WIFE", "CHIL") and tree.find(n.value)
                )
            for j in involved:
                self.alerts[j].append(item)

    def visible(self, root, mode, depth, closed=(), limit=180):
        levels = {root: 0}
        q = deque([root])
        links = set()
        self.truncated = False
        while q:
            i = q.popleft()
            if i in closed:
                continue
            for j, d, kind, f in self.edges[i]:
                if (
                    mode == 1
                    and d != -1
                    or mode == 2
                    and d != 1
                    or mode == 0
                    and i != root
                    and j not in levels
                ):
                    continue
                y = levels[i] + d
                if abs(y) > depth:
                    continue
                if j not in levels:
                    if len(levels) >= limit:
                        self.truncated = True
                        continue
                    levels[j] = y
                    q.append(j)
                if i != j:
                    links.add(
                        (min(i, j), max(i, j), 0, kind, f)
                        if d == 0
                        else (i, j, 1, kind, f)
                        if d == 1
                        else (j, i, 1, kind, f)
                    )
        return levels, sorted(links)


def insert(tree, kind):
    prefix = {"INDI": "I", "FAM": "F", "SOUR": "S", "REPO": "R"}[kind]
    from .identity import reserved
    i = 1
    used = reserved(tree.p) | {n.value for r in tree.roots for n in r.walk()} | set(tree.index)
    while f"@{prefix}{i}@" in used:
        i += 1
    key = f"@{prefix}{i}@"
    node = Node(Line(f"0 {key} {kind}", 0))
    pos = len(tree.roots) - int(tree.roots[-1].tag == "TRLR")
    tree.roots.insert(pos, node)
    tree.index[key].append(node)
    for j, r in enumerate(tree.roots):
        r.i = j
    return node


def create(
    p,
    first="",
    last="",
    birth="",
    anchor="",
    relation="",
    existing="",
    family="",
    slot="HUSB",
    ped="",
    second="",
    sex="",
    place="",
):
    tree = Tree(p)

    def lookup(x, kind):
        r = tree.find(x)
        if not r or r.tag != kind:
            raise ValueError(reference('network.select_a_unique_entry'))
        return r

    if existing:
        person = lookup(existing, "INDI")
    else:
        if not (first.strip() or last.strip()):
            raise ValueError(reference('network.enter_a_name'))
        person = insert(tree, "INDI")
        person.add("NAME", f"{first} /{last}/".strip())
        if sex:
            person.add("SEX", sex)
        if birth or place:
            b = person.add("BIRT")
            b.put("DATE", date_input(birth))
            b.put("PLAC", place)
    if relation:
        base = lookup(anchor, "INDI")
        f = lookup(family, "FAM") if family else insert(tree, "FAM")
        links = [
            (n.tag, n.value, None) for n in f.kids if n.tag in ("HUSB", "WIFE", "CHIL")
        ]
        opposite = "WIFE" if slot == "HUSB" else "HUSB"
        if not family:
            links.append(
                (
                    "CHIL"
                    if relation == "parent"
                    else opposite
                    if relation == "partner"
                    else slot,
                    base.id,
                    ped if relation == "parent" else None,
                )
            )
        elif not any(
            x == anchor and (role == "CHIL") == (relation == "parent")
            for role, x, _ in links
        ):
            raise ValueError(reference('network.choose_a_related_family'))
        links.append(
            (
                "CHIL" if relation == "child" else slot,
                person.id,
                ped if relation == "child" else None,
            )
        )
        tree.family(f, links)
    return tree.text(), person.id
