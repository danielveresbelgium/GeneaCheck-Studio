"""Pure merge proposals. A confirmed proposal is rebuilt before the transaction."""

from .i18n import reference, translate
from collections import Counter, defaultdict
from copy import deepcopy
from datetime import datetime
import re
from .tree import Tree
from .core import parse, decode, version
from .check import check


def require(test, reason):
    if not test:
        raise ValueError(reason)


def fingerprint(n):
    return n.tag, n.value, tuple(fingerprint(x) for x in n.kids)


def display(n):
    return " · ".join(x.value.replace("/", "") for x in n.walk() if x.value) or "—"


def critical(rs, results):
    return Counter(
        (
            rs[i][0].id or rs[i][0].tag,
            msg,
            detail if not msg.startswith("Structure") else "",
        )
        for level, i, msg, detail, _ in results
        if level == 0
    )


def path(edges, a, b):
    graph = defaultdict(set)
    for x, y in edges:
        graph[x].add(y)
    stack = [a]
    seen = set()
    while stack:
        x = stack.pop()
        if x == b:
            return True
        if x not in seen:
            seen.add(x)
            stack.extend(graph[x])
    return False


class Plan:
    def __init__(self, p, a, b):
        self.p = p
        self.head = p.head
        self.ids = (a, b)
        tree = Tree(p)
        self.people = [tree.find(x) for x in self.ids]
        require(
            a != b and all(r and r.tag == "INDI" for r in self.people),
            reference('merge.choose_two_distinct_people_with_unique_references'),
        )
        self.fields = {}
        left, right = self.people
        for tag in (
            "NAME",
            "SEX",
            "BIRT",
            "DEAT",
            "BAPM",
            "BURI",
            "CHR",
            "OCCU",
            "RESI",
        ):
            x, y = left.get(tag), right.get(tag)
            if not (x and y):
                continue
            for sub in [""] if tag in ("NAME", "SEX") else ["", "DATE", "PLAC"]:
                u, v = (x.get(sub), y.get(sub)) if sub else (x, y)
                if u and v and u.value != v.value and u.value and v.value:
                    self.fields[(tag, sub)] = (u.value, v.value)
        self.ready = False

    def preview(self, keep, choices):
        self.ready = False
        p = self.p
        require(
            p.head == self.head and keep in self.ids,
            reference('merge.reopen_comparison'),
        )
        tree = Tree(p)
        drop = next(x for x in self.ids if x != keep)
        a, b = [tree.find(x) for x in self.ids]
        target, other = tree.find(keep), tree.find(drop)
        require(
            not path(tree.edges(), keep, drop) and not path(tree.edges(), drop, keep),
            reference('merge.an_ancestor_and_descendant_cannot_be_merged'),
        )
        for r in (a, b):
            require(
                all(n.line.level >= 0 and not n.id for n in list(r.walk())[1:]),
                reference('merge.malformed_person_structure'),
            )
            for n in r.kids:
                if n.tag.startswith("_") and n.tag != "_UID" and (a if r == b else b).get(n.tag):
                    require(
                        all(
                            fingerprint(n) == fingerprint(z)
                            for z in (a if r == b else b).all(n.tag)
                        ),
                        n.tag + ' · ' + translate('merge.conflicting_custom_fields_require_expert_review'),
                    )
        for record in p.rs:
            for l in record:
                if l.level < 0 and drop in l.body:
                    raise ValueError(
                        reference('merge.unreadable_reference_in_a_damaged_line')
                    )
        self.loss = []
        self.updates = []
        self.families = []
        self.selected = {}
        both = set()
        for key, (x, y) in self.fields.items():
            ch = choices.get(key)
            require(
                ch and ch[0] in ("A", "B", "manual", "both"),
                '.'.join(filter(None, key)) + " · " + translate('merge.choose_a_value_for_every_conflict'),
            )
            k, sub = key
            if ch[0] == "both":
                require(
                    k not in ("SEX",),
                    reference('merge.only_one_sex_value_is_supported'),
                )
                both.add(k)
                value = "both"
            else:
                value = x if ch[0] == "A" else y if ch[0] == "B" else ch[1].strip()
                require(
                    value and not re.search(r"[\r\n\x00]", value),
                    '.'.join(filter(None, key)) + ' · ' + translate('merge.enter_a_verified_value'),
                )
                if k == "SEX":
                    require(
                        value in ("M", "F", "X", "U"),
                        reference('merge.select_a_valid_sex_value'),
                    )
            self.selected[".".join(key)] = [ch[0], value]
        for k in both:
            require(
                all(choices[key][0] == "both" for key in self.fields if key[0] == k),
                k + ' · ' + translate('merge.preserve_both_complete_events_or_choose_individual'),
            )

        def reconcile(x, y, k, sub=""):
            field = (k, sub)
            if (
                sub
                and x.value
                and y.value
                and x.value != y.value
                and field not in self.fields
            ):
                raise ValueError(reference('merge.incompatible_details'))
            if field in self.fields:
                value = self.selected[".".join(field)][1]
                for old in self.fields[field]:
                    if old != value:
                        self.loss.append((k, sub, old))
                x.value = value
            elif not x.value:
                x.value = y.value
            for child in y.kids:
                existing = x.get(child.tag)
                if not sub and child.tag in ("DATE", "PLAC") and existing:
                    require(
                        len(x.all(child.tag)) == len(y.all(child.tag)) == 1,
                        reference('merge.repeated_date_or_place_needs_expert_review'),
                    )
                    reconcile(existing, child, k, child.tag)
                elif (
                    existing
                    and child.tag
                    in (
                        "GIVN",
                        "SURN",
                        "NPFX",
                        "NSFX",
                        "SPFX",
                        "NICK",
                        "FORM",
                        "TYPE",
                        "PEDI",
                        "STAT",
                        "_UID",
                        "MAP",
                        "TIME",
                    )
                    and fingerprint(existing) != fingerprint(child)
                ):
                    raise ValueError(
                        k + "." + child.tag + " · " + translate('merge.incompatible_details_preserve_both_complete_entries_or')
                    )
                elif not any(fingerprint(child) == fingerprint(z) for z in x.kids):
                    require(
                        not (child.tag.startswith("_") and existing),
                        reference('merge.conflicting_custom_details'),
                    )
                    x.kids.append(child)

        originals = list(target.kids)
        for n in other.kids:
            k = n.tag
            match = next((x for x in originals if x.tag == k), None)
            if (
                match
                and k
                in (
                    "NAME",
                    "SEX",
                    "BIRT",
                    "DEAT",
                    "BAPM",
                    "BURI",
                    "CHR",
                    "OCCU",
                    "RESI",
                )
                and n == other.get(k)
                and k not in both
            ):
                if k == "NAME" and fingerprint(match) != fingerprint(n):
                    value = self.selected.get("NAME.", [None, match.value or n.value])[
                        1
                    ]
                    if value == n.value:
                        target.kids[target.kids.index(match)] = n
                        target.kids.append(match)
                    elif value == match.value:
                        target.kids.append(n)
                    else:
                        new = target.add("NAME", value)
                        target.kids.remove(new)
                        target.kids.insert(0, new)
                        target.kids.append(n)
                else:
                    reconcile(match, n, k)
            elif (
                match
                and k in ("CHAN", "RESN", "RFN", "RIN", "_UID", "CREA")
                and fingerprint(n) != fingerprint(match)
            ):
                # Retain the survivor's singleton administrative fields. Keep
                # imported timestamps intact and show the omitted value in preview.
                if k == "RESN":
                    raise ValueError("RESN · " + translate("edit.privacy"))
                if k in ("CHAN", "CREA") and not match.get("DATE") and n.get("DATE"):
                    match.kids.insert(0, n.get("DATE"))
                else:
                    self.loss.append((k, "", display(n)))
                for child in n.kids:
                    if child.tag == "DATE" and k in ("CHAN", "CREA"):
                        # Extensions under a date belong to that specific timestamp.
                        if any(c.tag != "TIME" or c.kids for c in child.kids):
                            raise ValueError(k + ".DATE · " + translate("merge.conflicting_custom_details"))
                        continue
                    if not any(fingerprint(child) == fingerprint(z) for z in match.kids):
                        match.kids.append(child)
            elif not any(fingerprint(n) == fingerprint(z) for z in originals):
                target.kids.append(n)
        require(
            not any(n.value == keep for n in target.walk()),
            reference('merge.a_link_would_point_back_to_the'),
        )
        touched = set()
        for r in tree.roots:
            if r == other:
                continue
            for n in list(r.walk()):
                if drop not in n.value:
                    continue
                require(
                    n.value == drop,
                    reference('merge.a_reference_is_embedded_in_text_review'),
                )
                require(
                    n.tag
                    not in (
                        "NOTE",
                        "TEXT",
                        "NAME",
                        "PLAC",
                        "FILE",
                        "TITL",
                        "DATE",
                        "CONT",
                        "CONC",
                    ),
                    reference('merge.uncertain_text_reference'),
                )
                require(
                    r != target,
                    reference('merge.a_link_would_point_back_to_the'),
                )
                self.updates.append((r.id or r.tag, n.tag, drop, keep))
                n.value = keep
                if r.tag == "FAM":
                    touched.add(r)
        for f in tree.kind("FAM"):
            roles = [
                n.tag
                for n in f.kids
                if n.tag in ("HUSB", "WIFE", "CHIL") and n.value == keep
            ]
            if roles:
                require(
                    len(set(roles)) == 1,
                    reference('merge.two_family_roles_would_become_one_person'),
                )
                touched.add(f)
        for link in target.kids:
            if link.tag in ("FAMC", "FAMS"):
                f = tree.find(link.value)
                require(
                    f and f.tag == "FAM",
                    reference('merge.a_family_reference_cannot_be_verified'),
                )
                touched.add(f)

        def unique(r, tags):
            seen = {}
            for n in r.kids[:]:
                if n.tag not in tags or (r != target and n.value != keep):
                    continue
                key = (n.tag, n.value)
                if key in seen:
                    reconcile(seen[key], n, n.tag)
                    r.kids.remove(n)
                else:
                    seen[key] = n

        unique(target, ["FAMC", "FAMS"])
        for f in sorted(touched, key=lambda f: f.i):
            require(
                tree.find(f.id) == f,
                reference('merge.family_reference_is_ambiguous'),
            )
            unique(f, ["HUSB", "WIFE", "CHIL"])
            self.families.append(f.id)
            for tag, reverse in [("FAMC", ["CHIL"]), ("FAMS", ["HUSB", "WIFE"])]:
                wanted = any(n.value == keep for n in f.kids if n.tag in reverse)
                exists = any(n.value == f.id for n in target.all(tag))
                require(
                    not exists or wanted,
                    reference('merge.repair_a_one_sided_family_link_first'),
                )
                if wanted and not exists:
                    target.add(tag, f.id)
                    self.updates.append((keep, tag, "", f.id))
        require(
            all(
                drop not in n.value for r in tree.roots if r != other for n in r.walk()
            ),
            reference('merge.unresolved_reference'),
        )
        tree.roots.remove(other)
        self.text = tree.text()
        require(
            version(self.text) == version(p.s)
            and decode(p.bom + self.text.encode(p.codec))[0] == self.text,
            reference('merge.encoding_or_version_changed'),
        )
        records = parse(self.text)
        require(
            len(records) == len(p.rs) - 1
            and not any(l.value == drop or l.id == drop for r in records for l in r),
            reference('merge.reference_check_failed'),
        )
        self.results = check(records, p.settings)
        extra = critical(records, self.results) - critical(p.rs, p.results)
        require(
            not extra,
            reference('merge.the_merge_introduces_a_new_error_correct'),
        )
        self.keep = keep
        self.drop = drop
        self.choices = deepcopy(choices)
        self.ready = True
        return self

    def commit(self, confirmed=False):
        require(
            confirmed and self.ready,
            reference('merge.explicit_confirmation_required'),
        )
        old = self.text
        self.preview(self.keep, self.choices)
        require(old == self.text, reference('merge.preview_changed'))
        p = self.p
        audit = dict(
            time=datetime.now().isoformat(timespec="seconds"),
            confirmed=True,
            retained=self.keep,
            removed=self.drop,
            originals=[p.rs[n.i].raw() for n in self.people],
            choices=self.selected,
            omitted=self.loss,
            families=self.families,
            updates=self.updates,
            findings=self.results,
            family_records={
                r[0].id: r.raw() for r in parse(self.text) if r[0].id in self.families
            },
            original_families={
                r[0].id: r.raw() for r in p.rs if r[0].id in self.families
            },
        )
        marks = p.marks | {"merge:" + str(p.head + 1): audit}
        if "_research" in marks:
            from .archive import workspace

            data = workspace(marks)
            for doc in data["documents"].values():
                doc["links"] = list(
                    dict.fromkeys(
                        self.keep if x == self.drop else x for x in doc.get("links", [])
                    )
                )
            for category in ("tasks", "evidence"):
                for entry in data[category].values():
                    target = entry.get("target", "")
                    if target == self.drop:
                        entry["target"] = self.keep
                    elif "/" in target and target.split("/")[0] in self.ids:
                        entry["previous_target"] = target
                        entry["target"] = self.keep
                        entry["caption"] = (
                            entry.get("caption", "") + " (review link after merge)"
                        )
            marks["_research"] = data
        p.change(
            "Merge · "
            + " + ".join(n.val("NAME").replace("/", "") for n in self.people),
            self.text,
            marks,
            verify=self.verify,
            critical="merge",
        )
        self.ready = False

    def verify(self, s):
        require(
            s == self.text and check(parse(s), self.p.settings) == self.results,
            reference('merge.merge_verification_failed'),
        )
