"""Revision-local identities for addressed GEDCOM data and review links.

An address locates a node in one revision only. A UUID follows a unique
semantic match within its original owner. Never guess based on position.
"""
from collections import defaultdict
from types import SimpleNamespace

from .archive import uid, workspace
from .identity import stamp
from .tree import Tree


GROUPS = ("tasks", "evidence", "documents")


def links(group, item):
    if group == "documents":
        return item.get("links", [])
    return [item["target"]] if item.get("target") else []


def shape(node):
    # A citation can change without changing the event it documents.
    # Preserve the order of multiline text and all non-citation details.
    return [node.tag, node.value, [shape(n) for n in node.kids if n.tag != "SOUR"]]


class Index:
    def __init__(self, records, owners):
        self.by_address = {}
        self.by_proof = defaultdict(list)
        self.tree = Tree(SimpleNamespace(rs=records))
        for key in owners:
            root = self.tree.find(key)
            if root:
                self._visit(root, key, stamp([key, root.tag]))

    def _visit(self, node, address, proof):
        self.by_address[address] = proof
        self.by_proof[proof].append(address)
        counts = defaultdict(int)
        for child in node.kids:
            counts[child.tag] += 1
            if child.tag != "SOUR" and "/" in address:
                # Nested citations can still be addressed through attributes.
                if not any(n.tag == "SOUR" for n in child.walk()):
                    continue
            path = f"{address}/{child.tag}:{counts[child.tag]}"
            self._visit(child, path, stamp([proof, shape(child)]))

    def unique(self, address):
        path = address
        while path:
            proof = self.by_address.get(path)
            if not proof or len(self.by_proof[proof]) != 1:
                return None
            path = path.rpartition("/")[0]
        return self.by_address[address]


def detach(item, address, binding, revision, group):
    history = item.setdefault("_detached", [])
    history.append(dict(address=address, revision=revision, binding=binding,
                        status=item.get("status"), caption=item.get("caption", ""),
                        completed=item.get("completed", "")))
    if group != "documents":
        item.update(previous_target=address, target="", status=0, caption="")
        if group == "tasks":
            item["completed"] = ""


def reconcile(p, records, marks, finding_moves, current):
    if "_research" not in marks:
        return
    data = workspace(marks)
    entries = [(group, key, item) for group in GROUPS for key, item in data[group].items()]
    previous = p.marks.get("_referenceIds", {})
    paths = {addr for group, key, item in entries for addr in links(group, item)
             if addr.startswith("@") and "/" in addr}
    owners = {addr.split("/")[0] for addr in paths}
    old = Index(p.rs, owners) if owners else None
    changed = records is not p.rs
    new = Index(records, owners) if changed and owners else old
    registry = {}
    valid_findings = {"finding:" + row[-1] for row in current}

    for group, key, item in entries:
        original = p.research[group].get(key, {})
        prior = links(group, original)
        updated = []
        assigned = {}
        for address in links(group, item):
            dest = address
            binding = previous.get(address)
            if binding and original.get("_linkIds", {}).get(address) != binding.get("id"):
                binding = None
            if address.startswith("finding:"):
                dest = finding_moves.get(address, address)
                if dest not in valid_findings:
                    dest = None
            elif address in paths:
                if address not in prior:
                    # Only a new explicit selection can establish a binding.
                    proof = new.unique(address)
                    if proof:
                        known = previous.get(address)
                        if not known or known.get("proof") != proof:
                            known = dict(id=uid(), proof=proof)
                        registry.setdefault(address, known)
                    else:
                        dest = None
                elif not changed:
                    if binding:
                        registry[address] = binding
                elif not binding:
                    # Do not endorse a possibly shifted legacy reference.
                    owner = address.split("/")[0]
                    before, after = old.tree.find(owner), new.tree.find(owner)
                    if not before or not after or p.rs[before.i].raw() != records[after.i].raw():
                        dest = None
                else:
                    proof = old.unique(address)
                    matches = new.by_proof.get(proof, [])
                    if not proof or proof != binding.get("proof") or len(matches) != 1 or not new.unique(matches[0]):
                        dest = None
                    else:
                        dest = matches[0]
                        registry[dest] = binding
            if not dest:
                detach(item, address, binding, p.head, group)
            else:
                updated.append(dest)
                if dest in registry and (address not in prior or binding):
                    assigned[dest] = registry[dest]["id"]
                if group != "documents":
                    if dest != address and address in paths:
                        # Old UI captions can contain an obsolete ordinal.
                        item.setdefault("_originalCaption", item.get("caption", ""))
                        item["caption"] = dest
                    item["target"] = dest
        if assigned or "_linkIds" in item:
            item["_linkIds"] = assigned
        if group == "documents" and "links" in item:
            item["links"] = updated
    if registry or previous:
        marks["_referenceIds"] = registry
    marks["_research"] = data


def inspect_links(p):
    """Report facts and suspicions separately without making changes."""
    import json
    from .core import parse
    from .archive import addresses

    registry = p.marks.get("_referenceIds", {})
    watch = {}
    for group in GROUPS:
        for key, item in p.research[group].items():
            meta = dict(group=group, key=key)
            if item.get("_detached"):
                yield dict(meta, reason="detached_history", certainty="history")
            for addr in links(group, item):
                if addr.startswith("@") and "/" in addr:
                    watch[group, key, addr] = item

    owners = {addr.split("/")[0] for _, _, addr in watch}
    now = Index(p.rs, owners)
    for root in now.tree.roots:
        for addr, node in addresses(root):
            if node is root or node.tag not in ("SOUR", "NOTE", "SNOTE", "OBJE", "REPO"):
                continue
            if node.value.startswith("@") and node.value.endswith("@") and node.value != "@VOID@":
                ref = now.tree.find(node.value)
                if not ref or ref.tag != node.tag:
                    yield dict(reason="invalid_pointer", certainty="confirmed", address=addr)

    legacy = {}
    for (group, key, addr), item in watch.items():
        meta = dict(group=group, key=key, address=addr)
        binding = registry.get(addr)
        stored = item.get("_linkIds", {}).get(addr)
        if addr not in now.by_address:
            continue  # included in missing_link
        if not stored:
            legacy[group, key, addr] = now.by_address[addr]
        elif not binding or binding.get("id") != stored or binding.get("proof") != now.by_address[addr]:
            yield dict(meta, reason="binding_mismatch", certainty="confirmed")
        elif not now.unique(addr):
            yield dict(meta, reason="ambiguous_reference", certainty="suspected")

    # A changed target at an unchanged legacy address can be either an edit
    # or a shift. Neither justifies an automatic reassignment.
    if not legacy:
        return
    for rev, content, raw in p.db.execute(
        "select id,content,marks from revisions where id<? order by id desc", (p.head,)
    ):
        data = json.loads(raw).get("_research", {})
        before = None
        for token, proof in list(legacy.items()):
            group, key, addr = token
            prior = data.get(group, {}).get(key, {})
            if addr not in links(group, prior):
                continue
            if before is None:
                before = Index(parse(content), owners)
            if before.by_address.get(addr) != proof:
                yield dict(reason="legacy_target_changed", certainty="suspected", group=group,
                           key=key, address=addr, compare_revision=rev)
                del legacy[token]
        if not legacy:
            break
    for group, key, addr in legacy:
        yield dict(reason="legacy_unverified", certainty="suspected",
                   group=group, key=key, address=addr)
