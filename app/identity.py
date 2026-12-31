"""Project-local cross-reference reservations and discovery provenance (#5)."""
import hashlib
import json
import re
from uuid import uuid4
from .core import parse
from .i18n import reference


def ids(records):
    return {r[0].id for r in records if r[0].id}


def reserved(p):
    """Include redo, even when the next commit will discard that history."""
    if not hasattr(p, "db"):
        return set(getattr(p, "reserved_ids", ()))
    db = p.db
    version = db.execute("pragma data_version").fetchone()
    cache = getattr(p, "_reservation_cache", None)
    if cache and not db.in_transaction and cache[:3] == (db, version, db.total_changes):
        high, previous = cache[3:]
        result = set(previous)
        rows = db.execute("select id,content,marks from revisions where id>?", (high,))
    else:
        high = None
        result = set()
        rows = db.execute("select id,content,marks from revisions")
    for revision, content, raw in rows:
        high = revision if high is None else max(revision, high)
        result.update(re.findall(r"(?:^|[\r\n])0{1,2} (@[^@\s]+@) ", content))
        marks = json.loads(raw)
        result.update(marks.get("_retiredIds", ()))
        for row in marks.get("_discoveries", []):
            result.update(row[k] for k in (*ROLES, "source") if row.get(k))
        # Retired sets are cumulative. Older versions can also write revisions,
        # so inspect their contents instead of trusting a version marker.
    if high is not None and not db.in_transaction:
        p._reservation_cache = (db, version, db.total_changes, high, frozenset(result))
    return result


def appended(p, before, revision):
    """Advance only across a committed append and head update.

    Redo truncation, triggers, rollback, direct SQL and external writes all
    force a fresh scan. Never persist or trust a marker from a project file.
    """
    cache = getattr(p, "_reservation_cache", None)
    if (cache and cache[0] is p.db and cache[2] == before
            and revision > cache[3] and p.db.total_changes == before + 2):
        p._reservation_cache = (*cache[:2], p.db.total_changes, *cache[3:])


def protect(p, records, marks):
    if records is p.rs:
        if not p.db.execute("select 1 from revisions where id>? limit 1", (p.head,)).fetchone():
            if "_retiredIds" in p.marks:
                marks["_retiredIds"] = p.marks["_retiredIds"]
            return
    from collections import Counter
    before = Counter(r[0].id for r in p.rs if r[0].id)
    after = Counter(r[0].id for r in records if r[0].id)
    if any(n > max(1, before[k]) for k, n in after.items()):
        raise ValueError(reference("kinship.ambiguous_link"))
    old, new = set(before), set(after)
    removed = old - new
    if removed and any(line.value.strip() in removed for r in records for line in r[1:]):
        raise ValueError(reference("merge.unresolved_reference"))
    used = reserved(p)
    prior = {r[0].id: r[0].tag for r in p.rs if r[0].id}
    if (new - old) & used or any(
        r[0].id in prior and prior[r[0].id] != r[0].tag for r in records
    ):
        raise ValueError(reference("kinship.ambiguous_link"))
    if used - new:
        marks["_retiredIds"] = sorted(used - new)


def signature(p, key, tag):
    matches = [r for r in p.rs if r[0].id == key]
    if not key or len(matches) != 1 or matches[0][0].tag != tag:
        raise ValueError(reference("message.person_changed_review_again"))
    return hashlib.sha256(matches[0].raw().encode()).hexdigest()


ROLES = {"target": "INDI", "parent_id": "INDI", "family": "FAM"}


def stamp(row):
    return hashlib.sha256(json.dumps(row, sort_keys=True).encode()).hexdigest()


def validate(p, row, index):
    entries = p.marks.get("_discoveryBindings", [])
    entry = entries[index] if index < len(entries) else {}
    if not isinstance(entry, dict) or entry.get("row") != stamp(row):
        raise ValueError(reference("message.person_changed_review_again"))
    since = entry.get("since")
    if type(since) is not int or not 1 <= since <= p.head:
        raise ValueError(reference("message.person_changed_review_again"))
    required = {row[role] for role in ROLES if row.get(role)}
    # An older writer may have removed and reintroduced a byte-identical
    # namesake. A matching current fingerprint alone cannot prove continuity.
    for content, in p.db.execute(
        "select content from revisions where id>=? and id<?", (since, p.head)
    ):
        if not required.issubset(ids(parse(content))):
            raise ValueError(reference("message.person_changed_review_again"))
    for role, tag in ROLES.items():
        key = row.get(role)
        if role == "target" or key:
            if entry.get(role) != [key, signature(p, key, tag)]:
                raise ValueError(reference("message.person_changed_review_again"))


def bind_reviews(p, rows):
    previous = p.marks.get("_discoveries", [])
    bindings = p.marks.get("_discoveryBindings", [])
    result = []
    for i, row in enumerate(rows):
        old = previous[i] if i < len(previous) else None
        if row == old:
            result.append(bindings[i] if i < len(bindings) else {})
            continue
        entry = {}
        if row.get("status") in ("Pending", "Accepted"):
            if old and old.get("status") == "Imported" and row["status"] == "Accepted":
                raise ValueError(reference("message.person_changed_review_again"))
            if old and old.get("status") != "Imported":
                validate(p, old, i)
                if old["target"] != row["target"] and (
                    row["status"] != "Pending" or row.get("original_target") != old["target"]
                ):
                    raise ValueError(reference("message.person_changed_review_again"))
            entry = {
                role: [row[role], signature(p, row[role], tag)]
                for role, tag in ROLES.items() if role == "target" or row.get(role)
            }
        prior_id = None
        if old and i < len(bindings) and old.get("status") != "Imported":
            if old.get("target") == row.get("target") and bindings[i].get("row") == stamp(old):
                prior_id = bindings[i].get("id")
        entry["id"] = prior_id or uuid4().hex
        entry["since"] = p.head + 1
        entry["row"] = stamp(row)
        result.append(entry)
    return result


def audit(p):
    """Read-only local diagnostics. Never infer a replacement target."""
    seen, previous, reused = set(), set(), set()
    for content, in p.db.execute("select content from revisions where id<=? order by id", (p.head,)):
        current = ids(parse(content))
        reused.update((current - previous) & seen)
        seen.update(current)
        previous = current
    findings = [{"reason": "reused_id", "id": x} for x in sorted(reused)]
    for i, row in enumerate(p.marks.get("_discoveries", [])):
        try:
            if row.get("status") in ("Accepted", "Pending"):
                validate(p, row, i)
        except (ValueError, KeyError, TypeError):
            findings.append({"reason": "unverified_discovery", "index": i})
        if row.get("source") and row["source"] not in previous:
            findings.append({"reason": "missing_source", "index": i})
    from .archive import location
    from .tree import Tree
    tree = Tree(p)
    local = set(p.research["documents"]) | {"finding:" + r[-1] for r in p.results}
    for group in ("tasks", "evidence", "documents"):
        for key, item in p.research[group].items():
            refs = item.get("links", []) if group == "documents" else [item.get("target")]
            for addr in refs:
                if addr and addr not in local and location(tree, addr) is None:
                    findings.append({"reason": "missing_link", "group": group, "key": key})
    from .references import inspect_links
    findings.extend(inspect_links(p))
    return findings


def diagnostics(p):
    for finding in audit(p):
        default = "suspected" if finding["reason"] == "unverified_discovery" else "confirmed"
        yield {"certainty": default, **finding}


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from .api import Core
    parser = argparse.ArgumentParser(description="Local read-only identity audit")
    parser.add_argument("project", type=Path)
    args = parser.parse_args()
    with Core(args.project.absolute(), origin="CLI", readonly=True) as core:
        print(json.dumps(list(diagnostics(core._p)), ensure_ascii=True))
