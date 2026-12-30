"""Local, preview-first branch deletion. No GUI or remote entry point."""
from collections import defaultdict, deque
from contextlib import closing
from copy import copy, deepcopy
from dataclasses import dataclass, field
from graphlib import CycleError, TopologicalSorter
import json
from pathlib import Path
import re
from weakref import ref as weakref

from . import backups, identity
from .archive import digest, document_path
from .project import Project
from .record_edit import validate
from .tree import Tree


@dataclass(frozen=True)
class Plan:
    root: str
    include_root: bool
    include_partners: bool
    revision: int
    descendants: tuple
    partners: tuple
    involved: tuple
    boundary_families: tuple
    protected: tuple
    people: tuple
    families: tuple
    removed_links: tuple
    _project: weakref = field(repr=False)
    _changes: int = field(repr=False)
    _text: str = field(repr=False)


def _integrity(p):
    for finding in identity.diagnostics(p):
        if finding["certainty"] != "history":
            raise ValueError(finding["reason"])


def _relationships(tree):
    parents, children = defaultdict(set), defaultdict(set)
    unions, origins = defaultdict(set), defaultdict(set)
    reverse = set()
    expected = set()
    graph = TopologicalSorter()
    if any(len(group) != 1 for group in tree.index.values()):
        raise ValueError("kinship.ambiguous_link")
    for record in tree.roots:
        key = record.id
        if record.tag not in ("INDI", "FAM"):
            continue
        if not key or any(n.line.level != 1 for n in record.kids):
            raise ValueError("kinship.ambiguous_link")
        wrong = ("HUSB", "WIFE", "CHIL") if record.tag == "INDI" else ("FAMC", "FAMS")
        if any(node.tag in wrong for node in record.kids):
            raise ValueError("kinship.ambiguous_link")
        if record.tag == "INDI":
            for tag in ("FAMC", "FAMS"):
                for node in record.all(tag):
                    edge = (key, tag, node.value)
                    if edge in reverse:
                        raise ValueError("kinship.ambiguous_link")
                    reverse.add(edge)
            continue
        for tag in ("HUSB", "WIFE", "CHIL"):
            nodes = record.all(tag)
            if tag != "CHIL" and len(nodes) > 1:
                raise ValueError("kinship.ambiguous_link")
            for node in nodes:
                person = node.value
                if person in children[key] or person in parents[key]:
                    raise ValueError("kinship.ambiguous_link")
                if tag == "CHIL":
                    children[key].add(person)
                    origins[person].add(key)
                    expected.add((person, "FAMC", key))
                else:
                    parents[key].add(person)
                    unions[person].add(key)
                    expected.add((person, "FAMS", key))
        for child in children[key]:
            graph.add(child, *parents[key])
    if expected != reverse:
        raise ValueError("kinship.ambiguous_link")
    try:
        graph.prepare()
    except CycleError as error:
        raise ValueError("branch.cycle", error.args[1]) from error
    return parents, children, unions, origins


def preview(p, root, *, include_root=False, include_partners=False):
    if type(include_root) is not bool or type(include_partners) is not bool:
        raise TypeError("branch.options")
    p.save()
    tree = Tree(p)
    if not root or not tree.find(root) or tree.find(root).tag != "INDI":
        raise ValueError("kinship.ambiguous_link")
    parents, children, unions, origins = _relationships(tree)
    _integrity(p)
    if any(r[0].level != 0 or any(
        line.id or not 1 <= line.level <= previous.level + 1
        for previous, line in zip(r, r[1:])
    ) for r in p.rs):
        raise ValueError("widgets.record_boundary")

    def walk(seeds):
        people, families = set(seeds), set()
        queue = deque(people)
        while queue:
            for family in unions[queue.popleft()] - families:
                families.add(family)
                queue.extend(children[family] - people)
                people.update(children[family])
        return people, families

    branch, involved = walk([root])
    descendants = branch - {root}
    partners = {i for f in involved for i in parents[f]} - branch
    boundary = {f for i in branch | partners for f in origins[i] | unions[i]} - involved
    # A second parent family or a union between two branch members is
    # a boundary. Keep the entire subtree and its incoming relationships.
    shared = {i for i in descendants if len(origins[i]) > 1}
    for f in involved:
        if len(parents[f] & branch) > 1:
            shared.update(parents[f])
    protected, retained = walk(shared)
    protected.update(i for i in partners if origins[i] or unions[i] - involved)
    if origins[root]:
        protected.add(root)
    # Keep ancestors needed to preserve a shared child's parent links.
    queue = deque(protected)
    while queue:
        for f in origins[queue.popleft()] & involved:
            retained.add(f)
            queue.extend(parents[f] - protected)
            protected.update(parents[f])
    protected.update(i for f in retained for i in parents[f])
    remove = descendants - protected
    if include_root and root not in protected:
        remove.add(root)
    if include_partners:
        remove.update(partners - protected)
    drop = {f for f in involved - retained
            if (parents[f] | children[f]) & remove
            and not children[f] - remove and len(parents[f] - remove) < 2}
    deleted = remove | drop
    links, output = [], []
    for record in tree.roots:
        owner = record.id
        for node in record.kids:
            if node.tag in ("HUSB", "WIFE", "CHIL", "FAMC", "FAMS") and (
                owner in deleted or node.value in deleted
            ):
                links.append((owner, node.tag, node.value))
        if owner in deleted:
            for line in p.rs[record.i][1:]:
                if line.level == 1 and line.tag in ("HUSB", "WIFE", "CHIL", "FAMC", "FAMS"):
                    continue
                for ref in re.findall(r"@[^@\s]+@", line.value):
                    target = tree.find(ref)
                    if ref not in deleted and target and target.tag in ("INDI", "FAM"):
                        raise ValueError("merge.unresolved_reference", owner, line.tag)
            continue
        if deleted.intersection(re.findall(r"@[^@\s]+@", record.value)):
            raise ValueError("merge.unresolved_reference", owner, record.tag)
        output.append(record.line.raw)
        for node in record.kids:
            allowed = ("FAMC", "FAMS") if record.tag == "INDI" else (
                ("HUSB", "WIFE", "CHIL") if record.tag == "FAM" else ()
            )
            if node.tag in allowed and node.value in deleted and not node.kids:
                continue
            for part in node.walk():
                if any(x in deleted for x in re.findall(r"@[^@\s]+@", part.value)):
                    raise ValueError("merge.unresolved_reference", owner, part.tag)
                output.append(part.line.raw)
    text = validate(p, "".join(output))
    affected = deleted | {i for i, _, _ in links}
    for group in (p.research, p.marks.get("_discoveries", [])):
        if affected.intersection(re.findall(r"@[^@\s]+@", json.dumps(group, ensure_ascii=False))):
            raise ValueError("branch.research_link")
    groups = (descendants, partners, involved, boundary, protected, remove, drop, links)
    return Plan(root, include_root, include_partners, p.head,
                *(tuple(sorted(group)) for group in groups), weakref(p), p.db.total_changes, text)


def verified_backup(p):
    p.save()
    path = backups.create(p.path, "protective", "branch")
    info = dict(backups.entries(p.path))[path]
    if path.is_symlink() or backups.checksum(path) != info["sha"]:
        raise ValueError("message.backup_integrity_check_failed")
    saved = Project(path, readonly=True)
    with closing(saved.db):
        # save_as relocates managed files alongside snapshot.gcs.
        expected = deepcopy(p.marks)
        for item in expected.get("_research", {}).get("documents", {}).values():
            if item.get("managed"):
                item["path"] = str(Path(path.name + ".documents") / Path(item["path"]).name)
                if digest(document_path(saved, item)) != item["sha"]:
                    raise ValueError("message.backup_integrity_check_failed")
        if (saved.db.execute("pragma integrity_check").fetchall() != [("ok",)]
                or saved.marks != expected or saved.history() != p.history()
                or (saved.source, saved.head, saved.s, saved.saved_settings)
                != (p.source, p.head, p.s, p.saved_settings)):
            raise ValueError("message.backup_integrity_check_failed")


def execute(p, plan, *, confirmed=False, authorization=None):
    if confirmed is not True:
        raise PermissionError("branch.confirmation_required")
    if type(plan) is not Plan or not plan.people or plan != preview(
        p, plan.root, include_root=plan.include_root, include_partners=plan.include_partners
    ):
        raise ValueError("project.reopen_project")

    def verify(text):
        staged = copy(p)
        staged.load()
        if text != plan._text or staged.head != plan.revision + 1:
            raise ValueError("project.reopen_project")
        _relationships(Tree(staged))
        _integrity(staged)
        # A long backup or validation can outlive an MCP request. Raising
        # here still rolls back the new revision and any truncated redo.
        if authorization is not None:
            authorization(plan)

    p.change("Delete family branch", plan._text, critical="branch", verify=verify)
