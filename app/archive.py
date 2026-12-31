"""Revision-local research data and lossless GEDCOM source changes."""

from .i18n import legacy, reference
from .tree import Tree
from . import local_files
from .network import insert
from pathlib import Path
from copy import deepcopy
import uuid, hashlib, shutil, re
from collections import defaultdict
from datetime import date

types = [
    legacy('archive.birth_certificate'),
    legacy('archive.baptism_record'),
    legacy('archive.marriage_certificate'),
    legacy('archive.death_certificate'),
    legacy('archive.burial_record'),
    legacy('archive.census_record'),
    legacy('archive.population_register'),
    legacy('archive.parish_register'),
    legacy('archive.notarial_record'),
    legacy('archive.newspaper'),
    legacy('archive.book'),
    "Website",
    legacy('archive.personal_correspondence'),
    legacy('archive.other_historical_document'),
]
source_fields = {
    "TITL": 'archive.source_title',
    "AUTH": 'archive.author_or_issuing_authority',
    "REPO": 'archive.repository_or_archive',
    "PUBL": 'archive.publication_details',
    "_PUBDATE": 'archive.publication_date',
    "REFN": 'archive.reference_number',
    "_COLLECTION": 'archive.collection',
    "_REGISTER": "Register",
    "_PAGE": 'archive.page_or_folio',
    "_URL": "URL",
    "_ACCESS": 'archive.access_date',
    "TEXT": 'archive.source_text',
    "NOTE": 'archive.notes',
}
cite_fields = {
    "PAGE": 'archive.page_or_folio',
    "_ENTRY": 'archive.entry_reference',
    "NOTE": 'archive.citation_notes',
    "TEXT": 'archive.extracted_text',
}
assessments = [
    'archive.unverified',
    'archive.under_investigation',
    'archive.supported',
    'archive.confirmed',
    'archive.conflicting_evidence',
]
statuses = [
    'archive.to_do',
    'archive.in_progress',
    'archive.waiting_for_information',
    'archive.completed',
]
extensions = {
    ".jpg",
    ".jpeg",
    ".png",
    ".tif",
    ".tiff",
    ".webp",
    ".pdf",
    ".txt",
    ".md",
    ".markdown",
}


def uid():
    return uuid.uuid4().hex


def today():
    return date.today().isoformat()


def workspace(marks):
    w = deepcopy(marks.get("_research", {}))
    if w.get("schema", 0) > 1:
        raise ValueError(reference('archive.newer_project_format'))
    for k in ("documents", "tasks", "evidence"):
        w.setdefault(k, {})
    w["schema"] = 1
    return w


def update(p, category, key, data, label):
    w = workspace(p.marks)
    key = key or uid()
    item = w[category].setdefault(key, {})
    item.update(data)
    if category == "tasks":
        item.setdefault("created", today())
        item["completed"] = (
            (item.get("completed") or today()) if item.get("status") == 3 else ""
        )
    p.change(label, marks=p.marks | {"_research": w})
    return key


def multiline(n):
    if not n:
        return ""
    return n.value + "".join(
        ("\n" if c.tag == "CONT" else "") + c.value
        for c in n.kids
        if c.tag in ("CONT", "CONC")
    )


def put(n, k, v):
    prior = n.get(k)
    if multiline(prior) == v:
        return
    if prior and (
        prior.value.startswith("@")
        or any(c.kids for c in prior.kids if c.tag in ("CONT", "CONC"))
    ):
        raise ValueError(
            reference('archive.linked_or_annotated_text_must_be_edited')
        )
    if not prior:
        prior = n.add(k)
    prior.kids = [c for c in prior.kids if c.tag not in ("CONT", "CONC")]
    parts = v.replace("\r", "").split("\n")
    prior.value = parts[0]
    for j, line in enumerate(parts[1:]):
        child = prior.add("CONT", line)
        prior.kids.insert(j, prior.kids.pop())
    if not v and not prior.kids:
        n.kids.remove(prior)


def source_values(tree, r):
    out = {k: multiline(r.get(k)) for k in source_fields}
    repo = tree.find(r.val("REPO"))
    if repo:
        out["REPO"] = repo.val("NAME")
    out["_TYPE"] = r.val("_TYPE")
    return out


def save_source(p, x, values):
    tree = Tree(p)
    r = tree.find(x) if x else insert(tree, "SOUR")
    if not r or r.tag != "SOUR":
        raise ValueError(reference('archive.ambiguous_source'))
    if not values.get("TITL", r.val("TITL")).strip():
        raise ValueError(reference('archive.enter_a_source_title'))
    old = source_values(tree, r)
    for k, v in values.items():
        if old.get(k) == v:
            continue
        if k == "REPO":
            if not v and r.get(k) and r.get(k).kids:
                raise ValueError(
                    reference('archive.the_archive_link_has_annotations')
                )
            if v:
                hits = [z for z in tree.kind("REPO") if z.val("NAME") == v]
                if len(hits) > 1:
                    raise ValueError(reference('archive.ambiguous_archive'))
                repo = hits[0] if hits else insert(tree, "REPO")
                if not hits:
                    repo.add("NAME", v)
                v = repo.id
            r.put(k, v)
        else:
            put(r, k, v)
    s = tree.text()
    if s != p.s:
        p.change("Source · " + r.val("TITL"), s)
    return r.id


def addresses(root):
    def descend(n, key):
        yield key, n
        counts = defaultdict(int)
        for child in n.kids:
            counts[child.tag] += 1
            yield from descend(
                child, key + "/" + child.tag + ":" + str(counts[child.tag])
            )

    return descend(root, root.id)


def location(tree, addr):
    root = tree.find(addr.split("/")[0])
    if not root:
        return None
    return next((n for key, n in addresses(root) if key == addr), None)


def citations(tree, source):
    for r in tree.roots:
        for key, n in addresses(r):
            if n.tag == "SOUR" and n.value == source:
                yield r, key, n


def delete_source(p, x):
    tree = Tree(p)
    r = tree.find(x)
    if not r or r.tag != "SOUR":
        raise ValueError(reference('archive.invalid_source'))
    w = workspace(p.marks)
    if any(
        x in n.value for owner in tree.roots if owner != r for n in owner.walk()
    ) or any(
        x in str(item)
        for k in ("documents", "tasks", "evidence")
        for item in w[k].values()
    ):
        raise ValueError(
            reference('archive.this_source_is_still_linked_no_changes')
        )
    tree.roots.remove(r)
    p.change("Remove source · " + r.val("TITL"), tree.text())


def citation_values(n):
    return {
        "PAGE": multiline(n.get("PAGE")),
        "_ENTRY": n.val("_ENTRY"),
        "NOTE": multiline(n.get("NOTE")),
        "TEXT": multiline(n.get("DATA").get("TEXT")) if n.get("DATA") else "",
        "QUAY": n.val("QUAY"),
    }


def save_citation(p, source, addr, values, existing=False):
    tree = Tree(p)
    dest = location(tree, addr)
    if not dest or not tree.find(source) or tree.find(source).tag != "SOUR":
        raise ValueError(reference('archive.select_a_source_and_record'))
    if existing:
        if dest.tag != "SOUR" or dest.value != source:
            raise ValueError(reference('archive.citation_changed'))
        n = dest
    else:
        n = dest.add("SOUR", source)
        addr += "/SOUR:" + str(len(dest.all("SOUR")))
    for k, v in values.items():
        if k == "TEXT":
            if v or n.get("DATA"):
                put(n.get("DATA") or n.add("DATA"), k, v)
        else:
            put(n, k, v)
    if tree.text() != p.s:
        p.change("Citation · " + tree.find(source).val("TITL"), tree.text())
    return addr


def digest(path):
    with local_files.local(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def document_path(p, item, *, confirm=None):
    raw = item.get("path")
    if not isinstance(raw, str) or not raw or Path(raw).suffix.lower() not in extensions:
        raise local_files.UnsafePath()
    if item.get("managed"):
        path = Path(raw)
        if (path.anchor or len(path.parts) != 2 or
                path.parent.name != p.path.name + ".documents"):
            raise ValueError(reference("message.invalid_relative_path"))
        return local_files.local(p.path.parent / path)
    return local_files.linked(raw, confirm)


def media_path(p, value, *, relative_only=False):
    path = Path(value)
    if path.anchor:
        if relative_only:
            raise local_files.UnsafePath()
        return local_files.local(value)
    if not value or ":" in value or not p.source or (relative_only and ".." in path.parts):
        raise local_files.UnsafePath()
    base = local_files.local(p.source).parent
    # GEDCOM may keep a local media directory beside the source directory.
    # Validate any traversed directory before stepping back out of it.
    if ".." in path.parts:
        for part in path.parts:
            base = base.parent if part == ".." else local_files.local(base / part)
        return base
    return local_files.local(base / path)


def document_status(p, item):
    try:
        if not document_path(p, item).is_file():
            return 3
        return 1 if item.get("managed") else 2
    except (OSError, ValueError, TypeError):
        return 4


def save_document(p, key, values, file=None, managed=False):
    values = dict(values)
    new = not key
    key = key or uid()
    if file:
        path = local_files.local(file).resolve(strict=True)
        if path.suffix.lower() not in extensions:
            raise ValueError(reference('archive.unsupported_file'))
        sha = digest(path)
        values["filename"] = path.name
        if not new and sha != workspace(p.marks)["documents"][key]["sha"]:
            raise ValueError(
                reference('archive.file_contents_differ_import_it_as_a')
            )
        if managed:
            folder = p.path.parent / (p.path.name + ".documents")
            local_files.local(folder)
            folder.mkdir(exist_ok=True)
            if folder.resolve().parent != p.path.parent.resolve():
                raise ValueError(reference('message.unsafe_directory'))
            target = folder / (uid() + path.suffix.lower())
            local_files.local(target)
            with path.open("rb") as src, target.open("xb") as dest:
                shutil.copyfileobj(src, dest)
            if digest(target) != sha:
                raise ValueError(reference('archive.copy_verification_failed'))
            path = target.relative_to(p.path.parent)
        values.update(path=str(path), sha=sha, managed=managed)
    elif new:
        raise ValueError(reference('archive.select_a_file'))
    return update(p, "documents", key, values, "Document · " + values.get("title", ""))


def research_checks(p, tree, events):
    w = workspace(p.marks)
    used = set()
    titles = {}
    for r in tree.roots:
        for key, n in addresses(r):
            if n.tag == "FILE" and n.value:
                try:
                    file = media_path(p, n.value)
                    if not file.is_file():
                        yield 1, reference('archive.missing_media_file'), r.id, n.value
                except (OSError, ValueError, TypeError):
                    yield 1, reference("files.unchecked"), r.id, n.value
            if n.tag == "SOUR" and n != r and r.tag != "HEAD":
                ref = tree.find(n.value)
                if not n.value or (
                    n.value.startswith("@") and (not ref or ref.tag != "SOUR")
                ):
                    yield 0, reference('archive.broken_source_link'), r.id, key
                if ref:
                    used.add(n.value)
                if not n.val("PAGE") and not n.val("_ENTRY") and not n.get("DATA"):
                    yield 2, reference('archive.incomplete_citation'), r.id, key
            if r.tag in ("INDI", "FAM") and n.tag in events and not n.get("SOUR"):
                yield 2, reference('archive.event_without_citation'), r.id, key
    for r in tree.kind("SOUR"):
        title = " ".join(r.val("TITL").casefold().split())
        if title and title in titles:
            yield 1, reference('archive.similar_source_title'), r.id, title
        titles[title] = r.id
        if r.id not in used and not any(
            r.id in d.get("links", []) for d in w["documents"].values()
        ):
            yield 3, reference('archive.uncited_source'), r.id, ""
    for k, d in w["documents"].items():
        status = document_status(p, d)
        if status == 4:
            yield 1, reference("files.unchecked"), k, d.get("title", "")
        elif status == 3:
            yield 1, reference('archive.missing_document'), k, d["title"]
    for k, e in w["evidence"].items():
        if e.get("status") == 4 or e.get("conflict"):
            yield 1, reference('archive.conflicting_evidence_alt'), k, e.get("title", "")
