from .i18n import reference
from .check import span
from collections import defaultdict, Counter


def repeats(r):
    roles = ("CHIL", "HUSB", "WIFE") if r.tag == "FAM" else ("FAMC", "FAMS")
    return [
        (k, x)
        for (k, x), count in Counter(
            (n.tag, n.value) for n in r.kids if n.tag in roles and n.value
        ).items()
        if count > 1
    ]


def consolidate(tree, r, k, x):
    """Explicit repair of one role, keeping the union of annotations."""
    from .merge import fingerprint

    nodes = [n for n in r.all(k) if n.value == x]
    if len(nodes) < 2 or not tree.find(x):
        raise ValueError(reference('kinship.ambiguous_link'))
    base = nodes[0]
    for node in nodes[1:]:
        for child in node.kids:
            if any(fingerprint(c) == fingerprint(child) for c in base.kids):
                continue
            if child.tag not in ("NOTE", "SOUR", "SNOTE", "OBJE") and base.get(
                child.tag
            ):
                raise ValueError(
                    reference('kinship.different_annotations_require_individual_review')
                )
            base.kids.append(child)
        r.kids.remove(node)
    return tree.text()


def _birth_key(person, years):
    dates = set()
    for event in person.all("BIRT"):
        for node in event.all("DATE"):
            bounds = span(node.value)
            if not bounds:
                return (True,)
            first = bounds[0]
            dates.add((first.year, bounds[1].year) if years else bounds[:2])
    if len(dates) != 1:
        return (True,)
    return False, dates.pop()[0]


def layout(levels, links, tree, *, sensitive=frozenset(), years=False):
    rows = defaultdict(list)
    families = defaultdict(lambda: [set(), {}])
    for i, k in levels.items():
        rows[k].append(i)
    for a, b, child, ped, f in links:
        parents, kids = families[f]
        parents.add(a)
        if child:
            kids[b] = ped
        else:
            parents.add(b)
    # Sort only visible siblings, using CHIL order for all ties.
    siblings = defaultdict(list)
    for f, (_, kids) in families.items():
        if len(kids) < 2:
            continue
        groups = defaultdict(dict)
        for link in tree.roots[f].all("CHIL"):
            child = tree.find(link.value)
            if child and child.i in kids:
                groups[levels[child.i]][child.i] = None
        for level, group in groups.items():
            if len(group) > 1:
                siblings[level].append(group)

    def birth_key(i):
        return (True,) if i in sensitive else _birth_key(tree.roots[i], years)

    # Keep partner chains adjacent where possible.
    for level, row in rows.items():
        inrow = set(row)
        seen = set()
        neighbours = defaultdict(list)
        for parents, _ in families.values():
            if len(parents) == 2:
                a, b = sorted(parents)
                if a in inrow and b in inrow:
                    neighbours[a].append(b)
                    neighbours[b].append(a)
        order = []
        blocks = {}
        anchors = {i for group in siblings[level] for i in group}
        for start in sorted(row, key=lambda i: len(neighbours[i]) != 1):
            if start in seen:
                continue
            chain = [start]
            seen.add(start)
            while True:
                nxt = next((x for x in neighbours[chain[-1]] if x not in seen), None)
                if nxt is None:
                    break
                chain.append(nxt)
                seen.add(nxt)
            # Move partners with the child unless they need their own sibling slot.
            children = anchors.intersection(chain)
            if len(children) == 1:
                anchor = children.pop()
                blocks[anchor] = chain
                order.append(anchor)
            else:
                order.extend(chain)
        for group in siblings[level]:
            slots = [j for j, i in enumerate(order) if i in group]
            for j, i in zip(slots, sorted(group, key=birth_key)):
                order[j] = i
        row[:] = [member for i in order for member in blocks.get(i, (i,))]
    coords = {
        i: ((j - (len(ids) - 1) / 2) * 292, k * 225)
        for k, ids in rows.items()
        for j, i in enumerate(ids)
    }
    paths = []
    lanes = Counter()
    for f, (parents, kids) in sorted(families.items()):
        members = sorted((coords[i] for i in parents))
        x, y = members[0]
        mid = x + 111
        start = y + 102
        lane = lanes[y]
        lanes[y] += 1
        if len(members) > 1:
            xx, yy = members[-1]
            if yy == y and xx - x == 292:
                points = [(x + 222, y + 51), (xx, y + 51)]
            else:
                h = max(y, yy) + 122 + 10 * (lane % 4)
                points = [
                    (x + 111, y + 102),
                    (x + 111, h),
                    (xx + 111, h),
                    (xx + 111, yy + 102),
                ]
            u, v = points[len(points) // 2 - 1 : len(points) // 2 + 1]
            mid = (u[0] + v[0]) / 2
            start = u[1]
            marriage = tree.roots[f].get("MARR")
            documented = marriage and marriage.value.upper() != "N"
            paths.append(
                (
                    "marriage" if documented else "partners",
                    points,
                    marriage.val("DATE") if documented else "",
                )
            )
        if not kids:
            continue
        bus = y + 165 + 12 * (lane % 4)
        for kid, ped in kids.items():
            cx, cy = coords[kid]
            cx += 111
            route = [(mid, start), (mid, bus), (cx, bus), (cx, cy)]
            if cy <= y:
                side = max(q[0] for q in coords.values()) + 260 + lane * 5
                route = [
                    (mid, start),
                    (mid, bus),
                    (side, bus),
                    (side, cy - 24),
                    (cx, cy - 24),
                    (cx, cy),
                ]
            paths.append(("child", route, ped))
    return coords, paths


def card_color(sex, dark):
    colors = {"M": ("#dceeff", "#223c4e"), "F": ("#ffe4ee", "#512f42")}
    return colors.get(sex, ("#e9edf0", "#343b41"))[int(bool(dark))]
