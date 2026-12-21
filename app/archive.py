"""Revision-local research data and lossless GEDCOM source changes."""

from .tree import Tree
from .network import insert
from pathlib import Path
from copy import deepcopy
import uuid, hashlib, shutil, re
from collections import defaultdict
from datetime import date

types = [
    "Birth certificate|Geboorteakte",
    "Baptism record|Doopakte",
    "Marriage certificate|Huwelijksakte",
    "Death certificate|Overlijdensakte",
    "Burial record|Begraafakte",
    "Census record|Volkstelling",
    "Population register|Bevolkingsregister",
    "Parish register|Parochieregister",
    "Notarial record|Notariële akte",
    "Newspaper|Krant",
    "Book|Boek",
    "Website",
    "Personal correspondence|Persoonlijke correspondentie",
    "Other historical document|Ander historisch document",
]
source_fields = {
    "TITL": "Source title|Brontitel",
    "AUTH": "Author or issuing authority|Auteur of instantie",
    "REPO": "Repository or archive|Bewaarplaats of archief",
    "PUBL": "Publication details|Publicatiegegevens",
    "_PUBDATE": "Publication date|Publicatiedatum",
    "REFN": "Reference number|Referentienummer",
    "_COLLECTION": "Collection|Collectie",
    "_REGISTER": "Register",
    "_PAGE": "Page or folio|Pagina of folio",
    "_URL": "URL",
    "_ACCESS": "Access date|Raadpleegdatum",
    "TEXT": "Source text|Brontekst",
    "NOTE": "Notes|Notities",
}
cite_fields = {
    "PAGE": "Page or folio|Pagina of folio",
    "_ENTRY": "Entry reference|Aktenummer",
    "NOTE": "Citation notes|Citatiegegevens",
    "TEXT": "Extracted text|Overgenomen tekst",
}
assessments = [
    "Unverified|Niet geverifieerd",
    "Under Investigation|In onderzoek",
    "Supported|Ondersteund",
    "Confirmed|Bevestigd",
    "Conflicting Evidence|Strijdig bewijs",
]
statuses = [
    "To Do|Te doen",
    "In Progress|Bezig",
    "Waiting for Information|Wacht op informatie",
    "Completed|Voltooid",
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
        raise ValueError("Newer project format.|Nieuwer projectformaat.")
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
            "Linked or annotated text must be edited separately.|Gekoppelde of geannoteerde tekst apart bewerken."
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
        raise ValueError("Ambiguous source.|Onduidelijke bron.")
    if not values.get("TITL", r.val("TITL")).strip():
        raise ValueError("Enter a source title.|Vul een brontitel in.")
    old = source_values(tree, r)
    for k, v in values.items():
        if old.get(k) == v:
            continue
        if k == "REPO":
            if not v and r.get(k) and r.get(k).kids:
                raise ValueError(
                    "The archive link has annotations.|De archiefkoppeling bevat toelichtingen."
                )
            if v:
                hits = [z for z in tree.kind("REPO") if z.val("NAME") == v]
                if len(hits) > 1:
                    raise ValueError("Ambiguous archive.|Onduidelijk archief.")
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
        raise ValueError("Invalid source.|Ongeldige bron.")
    w = workspace(p.marks)
    if any(
        x in n.value for owner in tree.roots if owner != r for n in owner.walk()
    ) or any(
        x in str(item)
        for k in ("documents", "tasks", "evidence")
        for item in w[k].values()
    ):
        raise ValueError(
            "This source is still linked. No changes were made.|Deze bron is nog gekoppeld. Niets gewijzigd."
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
        raise ValueError("Select a source and record.|Kies een bron en vermelding.")
    if existing:
        if dest.tag != "SOUR" or dest.value != source:
            raise ValueError("Citation changed.|Citatie gewijzigd.")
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
    with Path(path).open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def document_path(p, item):
    path = Path(item["path"])
    if item.get("managed"):
        if path.is_absolute() or ".." in path.parts:
            raise ValueError("Invalid relative path.")
        return p.path.parent / path
    return path


def save_document(p, key, values, file=None, managed=False):
    values = dict(values)
    new = not key
    key = key or uid()
    if file:
        path = Path(file).resolve(strict=True)
        if path.suffix.lower() not in extensions:
            raise ValueError("Unsupported file.|Niet ondersteund bestand.")
        sha = digest(path)
        values["filename"] = path.name
        if not new and sha != workspace(p.marks)["documents"][key]["sha"]:
            raise ValueError(
                "File contents differ. Import it as a new document.|Bestandsinhoud verschilt. Importeer als nieuw document."
            )
        if managed:
            folder = p.path.parent / (p.path.name + ".documents")
            folder.mkdir(exist_ok=True)
            if folder.resolve().parent != p.path.parent.resolve():
                raise ValueError("Unsafe directory.")
            target = folder / (uid() + path.suffix.lower())
            with path.open("rb") as src, target.open("xb") as dest:
                shutil.copyfileobj(src, dest)
            if digest(target) != sha:
                raise ValueError("Copy verification failed.|Kopiecontrole mislukt.")
            path = target.relative_to(p.path.parent)
        values.update(path=str(path), sha=sha, managed=managed)
    elif new:
        raise ValueError("Select a file.|Kies een bestand.")
    return update(p, "documents", key, values, "Document · " + values.get("title", ""))


def research_checks(p, tree, events):
    w = workspace(p.marks)
    used = set()
    titles = {}
    for r in tree.roots:
        for key, n in addresses(r):
            if (
                n.tag == "FILE"
                and n.value
                and not re.match(r"^[a-zA-Z]+://", n.value)
                and not n.value.startswith(("\\\\", "//"))
            ):
                file = Path(n.value)
                if not file.is_absolute():
                    file = Path(p.source).parent / file
                if not file.is_file():
                    yield 1, "Missing media file|Ontbrekend mediabestand", r.id, n.value
            if n.tag == "SOUR" and n != r and r.tag != "HEAD":
                ref = tree.find(n.value)
                if not n.value or (
                    n.value.startswith("@") and (not ref or ref.tag != "SOUR")
                ):
                    yield 0, "Broken source link|Defecte bronkoppeling", r.id, key
                if ref:
                    used.add(n.value)
                if not n.val("PAGE") and not n.val("_ENTRY") and not n.get("DATA"):
                    yield 2, "Incomplete citation|Onvolledige citatie", r.id, key
            if r.tag in ("INDI", "FAM") and n.tag in events and not n.get("SOUR"):
                yield 2, "Event without citation|Gebeurtenis zonder citatie", r.id, key
    for r in tree.kind("SOUR"):
        title = " ".join(r.val("TITL").casefold().split())
        if title and title in titles:
            yield 1, "Similar source title|Vergelijkbare brontitel", r.id, title
        titles[title] = r.id
        if r.id not in used and not any(
            r.id in d.get("links", []) for d in w["documents"].values()
        ):
            yield 3, "Uncited source|Ongebruikte bron", r.id, ""
    for k, d in w["documents"].items():
        if not document_path(p, d).is_file():
            yield 1, "Missing document|Ontbrekend document", k, d["title"]
    for k, e in w["evidence"].items():
        if e.get("status") == 4 or e.get("conflict"):
            yield 1, "Conflicting evidence|Strijdig bewijs", k, e.get("title", "")
