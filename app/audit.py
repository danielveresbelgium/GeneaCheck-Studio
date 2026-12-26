"""Read-only, visibility-scoped Core projections for AgentService."""

from collections import Counter, defaultdict, deque
from itertools import combinations
from graphlib import CycleError, TopologicalSorter
from .archive import addresses
from .check import span, limits
from .ordering import parts, tokens

EVENTS = set(
    "BIRT CHR BAPM DEAT BURI CREM RESI EMIG IMMI MARR DIV EVEN ADOP OCCU CENS".split()
)
ROLES = ("HUSB", "WIFE", "CHIL")


def source(view, s, detail, offset, limit):
    rows = []
    total = 0
    clipped = False

    def excerpt(value, length=300):
        nonlocal clipped
        clipped |= len(value) > length
        return value[:length]

    def fields(root, tags):
        out = defaultdict(list)
        for a in root.walk():
            if a.tag in tags and a.value:
                if len(out[a.tag]) < 4:
                    out[a.tag].append(excerpt(a.value))
                else:
                    nonlocal clipped
                    clipped = True
        return dict(out)

    for p in view.tree.kind("INDI"):
        if not view.allowed(p):
            continue
        for address, r in addresses(p):
            if r.tag == "SOUR" and r.value == s.id:
                if offset <= total < offset + limit:
                    item = dict(owner=p.id, address=address)
                    if detail:
                        item.update(
                            fields(
                                r,
                                ("PAGE", "TEXT", "QUAY", "WWW", "_URL")
                                if view.living
                                else ("PAGE", "QUAY"),
                            )
                        )
                    rows.append(item)
                total += 1
    metadata = (
        fields(
            s,
            (
                "AUTH",
                "PUBL",
                "ABBR",
                "REPO",
                "CALN",
                "WWW",
                "URL",
                "_URL",
                "NOTE",
                "DATA",
                "TEXT",
                "CONT",
                "CONC",
            ),
        )
        if view.living
        else {}
    )
    transcript = metadata.pop("TEXT", [])
    status = lambda x: "available" if x else ("absent" if view.living else "withheld")
    more = offset + len(rows) < total
    return dict(
        id=s.id,
        title=excerpt(s.val("TITL"), 500),
        metadata=metadata,
        transcription=transcript if detail else status(transcript),
        availability=dict(
            metadata="available" if s.val("TITL") else status(metadata),
            extended_metadata=status(metadata),
            title="available" if s.val("TITL") else "absent",
            transcription=status(transcript),
            archive=status(metadata.keys() & {"REPO", "CALN"}),
            url=status(metadata.keys() & {"WWW", "URL", "_URL"}),
            original="not_accessed",
            visible_citations=total,
        ),
        items=rows,
        next_offset=offset + limit if more else None,
        truncated=more or clipped,
        clipped=clipped,
    )


def intervals(p, pad):
    result = defaultdict(list)
    for event in p.kids:
        if event.tag in EVENTS:
            for d in event.all("DATE"):
                if d.value:
                    result[event.tag].append((d.value, span(d.value, pad)))
    return result


def chronology(view, people, families, parents, settings, baptism_years=1):
    old, _, _, _, _, pad = settings
    for p in people + families:
        events = intervals(p, pad)
        for tag, dates in events.items():
            for value, interval in dates:
                if not interval:
                    yield (
                        "warning",
                        "unparsed_date",
                        [p.id],
                        dict(event=tag, date=value[:100]),
                    )
            if tag in ("BIRT", "DEAT", "BAPM", "CHR", "BURI"):
                for (x, a), (y, b) in combinations(dates, 2):
                    if a and b and (a[1] < b[0] or b[1] < a[0]):
                        yield (
                            ("warning" if a[2] or b[2] else "error"),
                            "conflicting_dates",
                            [p.id],
                            dict(event=tag, dates=[x, y]),
                        )
        for before, after in (
            ("BIRT", "DEAT"),
            ("BIRT", "BAPM"),
            ("BIRT", "CHR"),
            ("BIRT", "BURI"),
            ("DEAT", "BURI"),
            ("DEAT", "CREM"),
            ("MARR", "DIV"),
        ):
            for x, a in events.get(before, []):
                for y, b in events.get(after, []):
                    if not a or not b:
                        continue
                    data = dict(events=[before, after], dates=[x, y])
                    if b[1] < a[0]:
                        yield (
                            (
                                "warning"
                                if a[2] or b[2] or before == "MARR"
                                else "error"
                            ),
                            after + "_before_" + before,
                            [p.id],
                            data,
                        )
                    elif (a[2] or b[2]) and b[0] < a[1]:
                        yield "warning", "uncertain_order", [p.id], data
                    if before == "BIRT" and after in ("BAPM", "CHR", "DEAT"):
                        threshold = old if after == "DEAT" else baptism_years
                        if (b[0].year - a[1].year, b[0].month, b[0].day) > (
                            threshold,
                            a[1].month,
                            a[1].day,
                        ):
                            yield (
                                "warning",
                                "high_age" if after == "DEAT" else "late_baptism",
                                [p.id],
                                dict(
                                    **data,
                                    years=threshold,
                                    minimum_days=(b[0] - a[1]).days,
                                ),
                            )


def cited(node):
    # A pointer or inline GEDCOM citation is a reference, not proof of content.
    return any(
        s.value.strip() or any(v.value.strip() for v in s.walk())
        for s in node.all("SOUR")
    )


def gaps(view, people, families, parents, settings):
    for p in people + families:
        if p.tag == "INDI":
            names = [parts(n) for n in p.all("NAME")]
            if not any(last or given for last, given in names):
                yield "missing", "name", [p.id], {}
            elif not any(given for _, given in names):
                yield "missing", "given_name", [p.id], {}
            elif not any(last for last, _ in names):
                yield "missing", "surname", [p.id], {}
            for tag in ("BIRT", "DEAT"):
                if not p.get(tag):
                    yield "missing", tag, [p.id], {}
        has_source = any(cited(n) for n in p.walk())
        if not has_source:
            yield "missing", "source", [p.id], {}
        for e in p.kids:
            if e.tag in EVENTS:
                if not cited(e):
                    yield (
                        "missing",
                        "event_SOUR",
                        [p.id],
                        dict(event=e.tag, record_has_source=has_source),
                    )
                for k in ("DATE", "PLAC"):
                    if not e.val(k).strip():
                        yield "missing", "event_" + k, [p.id], dict(event=e.tag)
                if not e.value.strip() and not any(a.value.strip() for a in e.walk()):
                    yield "missing", "empty_event", [p.id], dict(event=e.tag)
    for f in families:
        if sum(not child for _, child in view.graph.members[f]) < 2:
            yield "missing", "incomplete_family", [f.id], {}


def relationships(view, people, families, parents, settings):
    _, _, young, maternal, delay, pad = settings
    scope = set(families)
    for f in families:
        if not view.graph.members[f]:
            yield "missing", "empty_family", [f.id], {}
    for p in people:
        seen = set()
        for a in p.all("FAMS") + p.all("FAMC"):
            f = view.tree.find(a.value)
            if not f or f.tag != "FAM":
                yield (
                    "error",
                    "invalid_family",
                    [p.id],
                    dict(
                        tag=a.tag,
                        pointer=a.value[:100] if view.living else "unresolved",
                    ),
                )
            elif f in scope:
                if (f, a.tag) in seen:
                    yield "error", "duplicate_link", [p.id, f.id], dict(tag=a.tag)
                seen.add((f, a.tag))
                if not any(
                    v.value == p.id
                    and v.tag in ROLES
                    and (v.tag == "CHIL") == (a.tag == "FAMC")
                    for v in f.kids
                ):
                    yield "error", "missing_role", [p.id, f.id], dict(tag=a.tag)
    for f in families:
        seen = set()
        for a in f.kids:
            if a.tag not in ROLES:
                continue
            p = view.tree.find(a.value)
            if not p or p.tag != "INDI":
                yield (
                    "error",
                    "invalid_member",
                    [f.id],
                    dict(
                        tag=a.tag,
                        pointer=a.value[:100] if view.living else "unresolved",
                    ),
                )
                continue
            if p in seen or (a.tag != "CHIL" and len(f.all(a.tag)) > 1):
                yield "error", "conflicting_roles", [p.id, f.id], dict(tag=a.tag)
            seen.add(p)
            back = "FAMC" if a.tag == "CHIL" else "FAMS"
            if not any(v.value == f.id for v in p.all(back)):
                yield "error", "missing_" + back, [p.id, f.id], dict(tag=a.tag)
        for child, is_child in view.graph.members[f]:
            if not is_child:
                continue
            for parent, role in view.graph.members[f]:
                if role:
                    continue
                ids = [parent.id, child.id, f.id]
                b = span(date(child, "BIRT"), pad)
                a = span(date(parent, "BIRT"), pad)
                death = span(date(parent, "DEAT"), pad)
                if not a or not b:
                    yield "missing", "parent_dates", ids, {}
                else:
                    high = maternal if f.val("WIFE") == parent.id else 90
                    if (b[1] - a[0]).days < young * 365.25 or (
                        b[0] - a[1]
                    ).days > high * 365.25:
                        yield (
                            "warning",
                            "parent_age",
                            ids,
                            dict(
                                range_years=[young, high],
                                births=[date(n, "BIRT") for n in (parent, child)],
                            ),
                        )
                if death and b and (b[0] - death[1]).days > delay:
                    yield "warning", "posthumous", ids, dict(days_limit=delay)
    # Isolate a cycle, then continue with the remaining graph.
    graph = dict(parents)
    while graph:
        try:
            TopologicalSorter(graph).prepare()
            break
        except CycleError as exc:
            cycle = exc.args[1][:-1]
            yield "error", "cycle", [n.id for n in cycle], {}
            for n in cycle:
                graph.pop(n, None)


def date(p, tag):
    e = p.get(tag)
    return e.val("DATE")[:100] if e else ""


def lineage(person, parents):
    # Shortest visible paths only, including one-sided links accepted by Families.
    path = {person: None}
    todo = deque([person])
    while todo:
        n = todo.popleft()
        for parent in sorted(parents.get(n, ()), key=lambda x: x.id):
            if parent not in path:
                path[parent] = n
                todo.append(parent)
    return path


def kinship(p, q, parents):
    left, right = lineage(p, parents), lineage(q, parents)
    for older, younger, via in ((p, q, right), (q, p, left)):
        if older in via:
            ids = [older.id]
            node = older
            while node != younger:
                node = via[node]
                ids.append(node.id)
            return dict(
                type={2: "parent", 3: "grandparent"}.get(len(ids), "ancestor"),
                generations=len(ids) - 1,
                path=ids if len(ids) <= 8 else [older.id, younger.id],
                **({"path_shortened": True} if len(ids) > 8 else {}),
            ), True
    if parents.get(p, set()) & parents.get(q, set()):
        return dict(type="shared_parent"), False
    if left.keys() & right.keys():
        return dict(type="common_ancestor"), False
    return dict(type="not_established"), False


def lifetime(p, q, pad):
    if any(
        len(n.all(tag)) > 1 or (n.get(tag) and len(n.get(tag).all("DATE")) > 1)
        for n in (p, q)
        for tag in ("BIRT", "DEAT")
    ):
        return "uncertain"
    dates = [span(date(n, k), pad) for n in (p, q) for k in ("BIRT", "DEAT")]
    a, b, c, d = dates
    if any(x and x[2] for x in dates) or any(
        x and y and x[0] > y[1] for x, y in [(a, b), (c, d)]
    ):
        return "uncertain"
    if (b and c and b[1] < c[0]) or (d and a and d[1] < a[0]):
        return "disjoint"
    if not all(dates):
        return "unknown"
    return "overlap" if max(a[1], c[1]) <= min(b[0], d[0]) else "uncertain"


def family_context(view, n):
    result = {"partners": set(), "children": set()}
    for f, child in view.graph.links[n]:
        if not child:
            for m, kid in view.graph.members[f]:
                if m != n and view.allowed(m):
                    result["children" if kid else "partners"].add(m.id)
    return {k: sorted(v)[:8] for k, v in result.items()} | (
        {"truncated": True} if any(len(v) > 8 for v in result.values()) else {}
    )


def duplicates(view, people, families, parents, settings):
    index = defaultdict(lambda: deque(maxlen=32))

    def values(n):
        return dict(
            places={e.val("PLAC").casefold() for e in n.kids if e.val("PLAC")},
            sources={r["source"] for r in view.evidence(n)},
            families={f.id for f, _ in view.graph.links[n]},
        )

    for p in people:
        keys = {
            (tuple(tokens(last)), first)
            for last, given in map(parts, p.all("NAME"))
            if tokens(last)
            for first in tokens(given)
        }
        seen = set()
        for key in sorted(keys):
            for q in index[key]:
                if q in seen:
                    continue
                seen.add(q)
                left, right = values(p), values(q)
                reasons = {
                    k: (
                        "unknown"
                        if not v or not right[k]
                        else "shared"
                        if v & right[k]
                        else "different"
                    )
                    for k, v in left.items()
                }
                for tag in ("BIRT", "DEAT"):
                    x, y = date(p, tag), date(q, tag)
                    a, b = span(x, settings[-1]), span(y, settings[-1])
                    reasons[tag] = (
                        "unknown"
                        if not a or not b
                        else "same"
                        if x == y
                        else "disjoint"
                        if a[1] < b[0] or b[1] < a[0]
                        else "overlap"
                    )
                relation, risk = kinship(p, q, parents)
                reasons["lifespan"] = lifetime(p, q, settings[-1])
                family = [family_context(view, n) for n in (p, q)]
                if relation["type"] == "not_established" and any(
                    not child and (q, False) in view.graph.members[f]
                    for f, child in view.graph.links[p]
                ):
                    relation = dict(type="partner")
                yield (
                    "candidate",
                    "name_variant",
                    [p.id, q.id],
                    dict(
                        comparison=reasons,
                        cycle_risk=risk,
                        relationship=relation,
                        visible_family=family,
                        records=[view.person(p), view.person(q)],
                    ),
                )
            index[key].append(p)


AUDITS = dict(
    project_possible_duplicates=duplicates,
    project_missing_data=gaps,
    project_relationship_audit=relationships,
    project_date_conflicts=chronology,
)


def scan(view, name, id, severity, code, detail, offset, limit, baptism_years=1):
    everyone = view.tree.kind("INDI")
    people = [n for n in everyone if view.allowed(n)]
    excluded = Counter(
        "ambiguous_id" if view.tree.find(n.id) != n else "death_not_confirmed"
        for n in everyone
        if not view.allowed(n)
    )
    allowed = set(people)
    all_families = view.tree.kind("FAM")
    families = []
    omitted = Counter()
    parents = defaultdict(set)
    projected = 0
    for f in all_families:
        if view.tree.find(f.id) != f:
            omitted["ambiguous_id"] += 1
            continue
        members = view.graph.members[f]
        visible = [(n, c) for n, c in members if n in allowed]
        mixed = len(visible) != len(members)
        if not view.living and (not members or mixed):
            omitted[
                "mixed"
                if visible
                else "no_visible_members"
                if members
                else "no_resolved_members"
            ] += 1
        else:
            families.append(f)
        if name in ("project_relationship_audit", "project_possible_duplicates"):
            adults = {n for n, c in visible if not c}
            children = {n for n, c in visible if c}
            if adults and children:
                projected += int(mixed)
                for child in children:
                    parents[child].update(adults)
    options = {}
    if name == "project_date_conflicts":
        if type(baptism_years) is not int or not 0 <= baptism_years <= 100:
            raise ValueError("baptism_years")
        options["baptism_years"] = baptism_years
    settings = [view.c._p.settings[k] for k in limits]
    items, counts, codes = [], Counter(), Counter()
    total = 0
    clipped = False
    for level, key, ids, data in AUDITS[name](
        view, people, families, parents, settings, **options
    ):
        if (
            (id and id not in ids)
            or (severity and severity != level)
            or (code and code != key)
        ):
            continue
        if offset <= total < offset + limit:
            row = dict(severity=level, code=key, ids=ids[:50])
            clipped |= len(ids) > 50 or (
                detail
                and any(x.get("truncated") for x in data.get("visible_family", []))
            )
            row.update(
                {
                    k: v
                    for k, v in data.items()
                    if detail
                    or k
                    in (
                        "comparison",
                        "cycle_risk",
                        "relationship",
                        "event",
                        "tag",
                        "record_has_source",
                    )
                }
            )
            items.append(row)
        counts[level] += 1
        codes[key] += 1
        total += 1
    more = total > offset + limit
    return dict(
        items=items,
        total=total,
        by_severity=dict(counts),
        by_code=dict(codes),
        next_offset=offset + limit if more else None,
        truncated=more or clipped,
        coverage=dict(
            people=len(people),
            people_total=len(everyone),
            people_excluded=len(everyone) - len(people),
            people_reasons=dict(excluded),
            families_total=len(all_families),
            families_excluded=len(all_families) - len(families),
            family_reasons=dict(omitted),
            mixed_ancestry_families=projected,
            **options,
            families=len(families),
            include_living=view.living,
            method="variant_blocks_32"
            if name == "project_possible_duplicates"
            else "scoped_records",
        ),
    )
