"""Read-only, localized projection used by every publication format."""

from dataclasses import dataclass, field
from collections import defaultdict, deque
from datetime import date
import io, re, base64
from pathlib import Path
from .tree import Tree
from .check import span
from .ordering import ordered, fold
from .network import Network
from .presentation import events, states, severity, titles, explanations, pedigrees
from .archive import (
    workspace,
    multiline,
    document_path,
    statuses,
    assessments,
    types,
    digest,
)
from .matching import profiles, score

kinds = {
    "data": ("Complete tree data|Volledige stamboomgegevens", "ged json"),
    "chart": ("Family tree chart|Stamboomdiagram", "pdf png svg"),
    "person": ("Individual report|Persoonsrapport", "pdf docx"),
    "family": ("Family group report|Gezinsblad", "pdf docx"),
    "ancestors": ("Ancestor report|Voorouders", "pdf docx"),
    "descendants": ("Descendant report|Nakomelingen", "pdf docx"),
    "history": ("Family history|Familiegeschiedenis", "pdf docx"),
    "validation": ("Validation report|Validatierapport", "pdf docx csv md"),
    "duplicates": ("Duplicate review|Dubbelonderzoek", "pdf docx csv md"),
    "sources": ("Source catalogue|Bronnencatalogus", "pdf docx"),
    "documents": ("Document catalogue|Documentencatalogus", "pdf docx"),
    "research": ("Research report|Onderzoeksrapport", "pdf docx"),
    "workbook": ("Workbook|Werkmap", "xlsx csv md"),
    "website": ("Interactive website|Interactieve website", "html"),
}
scopes = {
    "all": "Complete project|Volledig project",
    "person": "Selected person|Gekozen persoon",
    "family": "Selected family|Gekozen gezin",
    "ancestors": "Ancestors|Voorouders",
    "descendants": "Descendants|Nakomelingen",
    "combined": "Connected tree|Verbonden stamboom",
    "selected": "Selected records|Geselecteerde vermeldingen",
    "filtered": "Current filtered findings|Huidige gefilterde bevindingen",
    "visible": "Current tree view|Huidige boomweergave",
}


def translate(s, nl):
    return s.split("|")[int(nl)] if "|" in s else s


def combine(*s):
    return " · ".join(str(x) for x in s if x)


def uncertain(r):
    d = r.get("DEAT")
    if not d or d.value.upper() == "N":
        return True
    when = span(d.val("DATE"))
    if when:
        return when[1] >= date.today()
    return d.value.upper() != "Y" or bool(d.val("DATE"))


def fullname(r):
    return " ".join(r.val("NAME").replace("/", " ").split())


def protected(r):
    return any(
        n.tag == "RESN" and n.value.upper() in ("PRIVACY", "CONFIDENTIAL", "LOCKED")
        for n in r.walk()
    )


@dataclass
class Options:
    kind: str = "history"
    scope: str = "all"
    root: int = -1
    selected: set = field(default_factory=set)
    filtered: object = None
    archived: list = field(default_factory=list)
    visible: object = None
    generations: int = 4
    nl: bool = False
    title: str = ""
    author: str = ""
    cover: bool = False
    toc: bool = True
    font: int = 11
    paper: str = "A4"
    landscape: bool = False
    margin: int = 18
    numbering: bool = True
    citations: bool = True
    findings: bool = True
    notes: bool = False
    photos: bool = False
    documents: bool = False
    transcripts: bool = False
    living: str = "mask"
    years: bool = True
    contacts: bool = False
    private: bool = False
    public_docs: set = field(default_factory=set)
    dark: bool = False
    marriages: bool = True
    tiled: bool = False
    scale: int = 3


class Publication:
    def __init__(self, p, o):
        self.o = o
        self.p = p
        self.tree = tree = Tree(p)
        self.net = Network(tree)
        self.warning = []
        T = self.t
        self.title = self.clean(o.title.strip() or T(kinds[o.kind][0]))
        self.author = self.clean(o.author)
        self.people = {}
        self.families = {}
        self.sources = {}
        self.docs = []
        self.tasks = []
        self.notes = []
        self.findings = []
        self.dupes = []
        self.links = []
        self.cites = []
        self.eventrows = []
        everyone = ordered(tree, "INDI")
        families = ordered(tree, "FAM")
        self.uncertain = {r.i for r in everyone if uncertain(r) or protected(r)}
        self.sensitive = {
            r.i
            for r in everyone
            if (o.living != "include" and r.i in self.uncertain)
            or (not o.private and protected(r))
        }
        self.redact = []
        for r in everyone:
            if r.i in self.sensitive:
                for n in r.all("NAME"):
                    self.redact.extend(
                        v
                        for v in (n.value, " ".join(n.value.replace("/", " ").split()))
                        if v.strip()
                    )
        self.levels = {}
        self.paths = []
        allowed = set()
        full = o.scope in ("all", "filtered")
        if full:
            allowed = {r.i for r in everyone + families}
        elif o.scope == "selected":
            allowed = set(o.selected)
        elif o.scope == "visible":
            if not o.visible:
                raise ValueError(T("Open Family Tree first.|Open eerst Stamboom."))
            self.levels, self.paths = o.visible
            allowed = set(self.levels)
        elif o.root < 0:
            raise ValueError(T("Select a record.|Kies een vermelding."))
        elif o.scope in ("person", "family"):
            allowed = {o.root}
        else:
            self.levels, self.paths = self.net.visible(
                o.root,
                {"ancestors": 1, "descendants": 2, "combined": 3}[o.scope],
                o.generations,
                limit=len(everyone) + 1,
            )
            allowed = set(self.levels)

        def members(f):
            return [
                (x.tag, tree.find(x.value))
                for x in f.kids
                if x.tag in ("HUSB", "WIFE", "CHIL")
                and tree.find(x.value)
                and tree.find(x.value).tag == "INDI"
            ]

        if not full:
            for f in families:
                if f.i in allowed:
                    allowed.update(n.i for _, n in members(f))
            for f in families:
                m = members(f)
                if o.scope == "person" and any(n.i == o.root for _, n in m):
                    allowed.add(f.i)
                    allowed.update(n.i for _, n in m)
                elif (
                    o.scope not in ("person", "family")
                    and sum(n.i in allowed for _, n in m) >= 2
                ):
                    allowed.add(f.i)
        self.hidden = self.sensitive & allowed
        self.free = not self.sensitive and not o.years and o.contacts
        self.allow_notes = self.free and o.notes
        self.restricted_assets = not self.free or not o.notes
        if self.sensitive:
            self.pattern = (
                re.compile(
                    "|".join(
                        re.escape(v)
                        for v in sorted(set(self.redact), key=len, reverse=True)
                    ),
                    re.I,
                )
                if self.redact and len(self.redact) < 3000
                else None
            )
        else:
            self.pattern = None
        if self.pattern:
            self.title = self.pattern.sub(T("Private|Privé"), self.title)
            self.author = self.pattern.sub(T("Private|Privé"), self.author)
        self.sourceids = set()
        for r in everyone:
            if r.i not in allowed:
                continue
            masked = r.i in self.sensitive
            if masked and (o.living == "exclude" or (protected(r) and not o.private)):
                continue
            label = (
                T("Private person|Privépersoon")
                if masked
                else self.clean(fullname(r) or T("Unnamed person|Naamloos persoon"))
            )
            item = self.entry(label)
            self.people[r.i] = item
            if not masked:
                item["aliases"] = ", ".join(
                    self.clean(n.value.replace("/", "")) for n in r.all("NAME")[1:]
                )
                item["sex"] = T(
                    {
                        "M": "Male|Man",
                        "F": "Female|Vrouw",
                        "U": "Unknown|Onbekend",
                        "X": "Other|Anders",
                    }.get(r.val("SEX"), "")
                )
                self.fill(r, item)
        for f in families:
            if f.i not in allowed or (protected(f) and not o.private):
                continue
            m = members(f)
            shown = [(k, n) for k, n in m if n.i in self.people]
            if m and not shown:
                continue
            partners = [n.i for k, n in shown if k != "CHIL"]
            children = [n.i for k, n in shown if k == "CHIL"]
            label = " & ".join(self.people[i]["name"] for i in partners) or T(
                "Family|Gezin"
            ) + " " + str(len(self.families) + 1)
            item = self.entry(label)
            self.families[f.i] = item
            item.update(partners=partners, children=children)
            if not any(n.i in self.sensitive for _, n in m):
                self.fill(f, item)
            for k, n in shown:
                person = self.people[n.i]
                person["families"].append(f.i)
                if k == "CHIL":
                    person["parents"].extend(partners)
                    code = next(
                        (
                            x.val("PEDI").upper()
                            for x in n.all("FAMC")
                            if x.value == f.id
                        ),
                        "",
                    )
                    role = T("Child|Kind") + (
                        " (" + T(pedigrees.get(code, "Other|Anders")) + ")"
                        if code
                        else ""
                    )
                else:
                    person["partners"].extend(i for i in partners if i != n.i)
                    person["children"].extend(children)
                    role = T("Partner")
                self.links.append([label, role, person["name"]])
        body = self.people | self.families
        if o.citations:
            for r in ordered(tree, "SOUR"):
                if not full and r.id not in self.sourceids and r.i not in allowed:
                    continue
                if protected(r) and not o.private:
                    continue
                if self.sensitive and r.id not in self.sourceids:
                    continue
                repo = tree.find(r.val("REPO"))
                self.sources[r.i] = [
                    self.safe(r.val("TITL")) or T("Source|Bron"),
                    self.safe(r.val("AUTH")),
                    self.safe(repo.val("NAME") if repo else ""),
                    self.safe(r.val("REFN")),
                    self.safe(r.val("PUBL")),
                    self.safe(multiline(r.get("NOTE"))) if self.allow_notes else "",
                ]
        if o.findings or o.kind in ("validation", "duplicates"):
            matches = None
            active = p.results if o.scope != "filtered" else o.filtered or []
            for level, i, msg, detail, key in active:
                if (
                    o.scope == "person"
                    and i != o.root
                    and not (self.tree.roots[i].tag == "FAM" and i in self.families)
                ):
                    continue
                if i not in allowed and not (
                    full and tree.roots[i].tag not in ("INDI", "FAM")
                ):
                    continue
                if i in self.sensitive or (
                    tree.roots[i].tag in ("FAM", "INDI") and i not in body
                ):
                    continue
                r = tree.roots[i]
                if r.tag == "FAM" and any(n.i in self.sensitive for _, n in members(r)):
                    continue
                if r.tag == "SOUR" and i not in self.sources:
                    continue
                if any(
                    tree.find(x) and tree.find(x).i in self.sensitive
                    for x in re.findall(r"@[^@\s]+@", detail)
                ):
                    continue
                kind = msg.split("|")[0]
                subj = (
                    body[i]["name"]
                    if i in body
                    else self.sources[i][0]
                    if i in self.sources
                    else T("File|Bestand")
                )
                status = T(states[p.marks.get(key, 0)])
                if kind == "Possible duplicate":
                    other = tree.find(detail)
                    if not other or other.i not in self.people:
                        continue
                    if matches is None:
                        matches = profiles(p.rs, p.settings)
                    value, why = score(matches[i], matches[other.i], p.settings)
                    decision = p.marks.get("pair:" + key)
                    self.dupes.append(
                        [
                            subj,
                            self.people[other.i]["name"],
                            str(value) + "/100",
                            combine(*(T(k) + f" {s:+}" for k, s in why)),
                            T("Not duplicates|Geen dubbelen")
                            if decision == "different"
                            else T("Deferred|Uitgesteld")
                            if decision
                            else status,
                        ]
                    )
                self.findings.append(
                    [
                        T(severity[level]),
                        subj,
                        T(titles.get(kind, msg)),
                        T(explanations.get(kind, msg)),
                        status,
                        self.safe(p.marks.get("note:" + key, ""))
                        if self.allow_notes
                        else "",
                    ]
                )
        if o.scope == "filtered" and o.archived:
            from types import SimpleNamespace
            from dataclasses import replace
            from .core import parse

            by_revision = defaultdict(list)
            for row, archive in o.archived:
                by_revision[archive[0]].append((row, archive[1]))
            for rev, entries in by_revision.items():
                text, marks = p.db.execute(
                    "select content,marks from revisions where id=?", (rev,)
                ).fetchone()
                import json

                previous = SimpleNamespace(
                    rs=parse(text),
                    settings=p.settings,
                    marks=json.loads(marks),
                    results=[],
                    source=p.source,
                    path=p.path,
                )
                for item, note in entries:
                    previous.marks[item[-1]] = 3
                    previous.marks["note:" + item[-1]] = note
                    previous.marks.pop("pair:" + item[-1], None)
                prior = Publication(
                    previous,
                    replace(
                        o,
                        filtered=[r for r, n in entries],
                        archived=[],
                        documents=False,
                        photos=False,
                    ),
                )
                self.findings += prior.findings
                self.dupes += prior.dupes
        data = workspace(p.marks)
        ids = {
            tree.roots[i].id
            for i in (set(body) | set(self.sources)) - self.sensitive
            if tree.roots[i].id
        }
        if self.free:
            for group in ("tasks", "evidence"):
                for d in data[group].values():
                    if not full and d.get("target", "").split("/")[0] not in ids:
                        continue
                    if not o.notes:
                        continue
                    row = [
                        self.safe(d.get("title", "")),
                        T(
                            (statuses if group == "tasks" else assessments)[
                                d.get("status", 0)
                            ]
                        ),
                        self.safe(d.get("caption", "")),
                        self.safe(
                            combine(
                                *(
                                    d.get(k, "")
                                    for k in (
                                        "description",
                                        "reason",
                                        "conflict",
                                        "notes",
                                    )
                                )
                            )
                        ),
                    ]
                    (self.tasks if group == "tasks" else self.notes).append(row)
        for k, d in data["documents"].items():
            if not o.private and k not in o.public_docs:
                continue
            if self.restricted_assets:
                continue
            if o.kind == "person" and self.tree.roots[o.root].id not in d.get(
                "links", []
            ):
                continue
            if not full and not set(d.get("links", [])) & ids:
                continue
            if d.get("links") and any(x not in ids for x in d["links"]):
                continue
            img = ""
            if o.documents and o.kind not in (
                "chart",
                "workbook",
                "validation",
                "duplicates",
            ):
                img = self.picture(document_path(p, d), d.get("sha"))
            self.docs.append(
                [
                    self.safe(d.get("title", "")),
                    self.safe(d.get("type", "")),
                    self.safe(d.get("date", "")),
                    self.safe(d.get("description", "")),
                    self.safe(d.get("transcript", "")) if o.transcripts else "",
                    img,
                ]
            )
        if (
            o.photos
            and o.kind not in ("chart", "workbook", "validation", "duplicates")
            and not self.restricted_assets
            and o.private
        ):
            base = Path(p.source).parent.resolve()
            for i, item in body.items():
                for link in tree.roots[i].all("OBJE"):
                    media = tree.find(link.value) or link
                    for f in media.all("FILE"):
                        path = Path(f.value)
                        if (
                            path.is_absolute()
                            or ".." in path.parts
                            or ":" in f.value
                            or not (base / path).resolve().is_relative_to(base)
                        ):
                            self.warning.append(
                                T(
                                    "Skipped non-local or external media|Extern medium overgeslagen"
                                )
                            )
                            continue
                        if path.suffix.lower() not in (
                            ".jpg",
                            ".jpeg",
                            ".png",
                            ".tif",
                            ".tiff",
                            ".webp",
                        ):
                            continue
                        image = self.picture(base / path)
                        if image:
                            item["images"].append(
                                [
                                    self.safe(
                                        f.val("TITL")
                                        or media.val("TITL")
                                        or item["name"]
                                    ),
                                    image,
                                ]
                            )
        if not self.levels:
            self.assign_generations()
        if o.kind == "research" and not self.allow_notes:
            self.warning.append(
                T(
                    "Research text is blocked. Review the Privacy tab.|Onderzoekstekst is geblokkeerd. Controleer Privacy."
                )
            )
        if o.kind == "documents" and not self.docs:
            self.warning.append(
                T(
                    "No approved documents. Review the Privacy tab.|Geen vrijgegeven documenten. Controleer Privacy."
                )
            )
        if self.restricted_assets and (
            o.notes or o.photos or o.documents or o.transcripts
        ):
            self.warning.append(
                T(
                    "Privacy settings suppress free text and media.|Privacyinstellingen verbergen vrije tekst en media."
                )
            )

    def t(self, s):
        return translate(s, self.o.nl)

    def clean(self, s):
        s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s or "")
        if not self.o.contacts:
            s = re.sub(
                r"(?i)\S+@\S+|(?:https?://|www\.)\S+|\+?\d[\d ()-]{6,}\d", "[…]", s
            )
        return s

    def safe(self, s):
        s = self.clean(s)
        if self.pattern:
            s = self.pattern.sub(self.t("Private|Privé"), s)
        elif self.sensitive and self.redact:
            return ""
        if self.o.years:
            s = re.sub(r"\b\d{1,2}[ /.-]+(?:\w+)[ /.-]+(\d{3,4})\b", r"\1", s)
        return s

    def entry(self, name):
        return dict(
            name=name,
            aliases="",
            sex="",
            events=[],
            parents=[],
            partners=[],
            children=[],
            families=[],
            sources=[],
            notes=[],
            images=[],
            birth="",
            death="",
            marriage="",
        )

    def fill(self, r, item):
        T = self.t
        for n in r.kids:
            if n.tag in events:
                d = self.clean(n.val("DATE"))
                if n.tag == "BIRT" and self.o.years:
                    d = " – ".join(re.findall(r"\b\d{3,4}\b", d))
                place = self.safe(n.val("PLAC"))
                value = self.safe(n.value) if n.value != "Y" and n.tag != "BIRT" else ""
                tag = T(events[n.tag])
                line = combine(value, d, place)
                if n.tag in ("BIRT", "DEAT", "MARR"):
                    item[
                        {"BIRT": "birth", "DEAT": "death", "MARR": "marriage"}[n.tag]
                    ] = line
                item["events"].append([tag, line])
                self.eventrows.append([item["name"], tag, d, place, value])
            if n.tag == "NOTE" and self.allow_notes and not n.value.startswith("@"):
                item["notes"].append(self.safe(multiline(n)))
            if self.o.citations:
                for ref in n.walk():
                    if ref.tag != "SOUR":
                        continue
                    src = self.tree.find(ref.value)
                    if src and protected(src) and not self.o.private:
                        continue
                    if src:
                        self.sourceids.add(src.id)
                    title = self.safe(
                        src.val("TITL")
                        if src
                        else ref.value
                        if not ref.value.startswith("@")
                        else ""
                    ) or T("Unidentified source|Onbekende bron")
                    claim = T(
                        events.get(
                            n.tag,
                            {"NAME": "Name|Naam", "SEX": "Sex|Geslacht"}.get(
                                n.tag, "Record"
                            ),
                        )
                    )
                    page = self.safe(ref.val("PAGE"))
                    num = self.safe(ref.val("_ENTRY"))
                    item["sources"].append(combine(claim, title, page, num))
                    self.cites.append(
                        [item["name"], claim, title, page, num, ref.val("QUAY")]
                    )

    def picture(self, path, expected=None):
        try:
            from PIL import Image, ImageOps

            if expected and digest(path) != expected:
                raise ValueError("changed")
            if path.suffix.lower() == ".pdf":
                import pypdfium2 as pdf

                doc = pdf.PdfDocument(str(path))
                page = doc[0]
                bitmap = page.render(scale=min(2, 1800 / max(page.get_size())))
                im = bitmap.to_pil().copy()
                bitmap.close()
                page.close()
                doc.close()
                self.warning.append(
                    self.t(
                        "PDF documents use the first page.|PDF-documenten tonen de eerste pagina."
                    )
                )
            else:
                with Image.open(path) as src:
                    im = ImageOps.exif_transpose(src).convert("RGB")
            im.thumbnail((1800, 1800))
            im.info.clear()
            buf = io.BytesIO()
            im.convert("RGB").save(buf, "JPEG", quality=90)
            return base64.b64encode(buf.getvalue()).decode()
        except Exception:
            self.warning.append(
                self.t(
                    "An image was missing, changed or unreadable.|Een afbeelding ontbreekt, is gewijzigd of onleesbaar."
                )
            )
            return ""

    def assign_generations(self):
        # Give partners a common level when the tree does not constrain them.
        queue = deque(
            i
            for i, v in self.people.items()
            if not v["parents"]
            and not any(self.people[j]["parents"] for j in v["partners"])
            and (v["children"] or v["partners"])
        )
        self.levels = dict.fromkeys(queue, 0)
        while queue:
            i = queue.popleft()
            for partner in self.people[i]["partners"]:
                if partner not in self.levels:
                    self.levels[partner] = self.levels[i]
                    queue.append(partner)
            for c in self.people[i]["children"]:
                if c not in self.levels:
                    self.levels[c] = self.levels[i] + 1
                    queue.append(c)
        for i in self.people:
            self.levels.setdefault(i, None)

    def names(self, refs):
        return ", ".join(self.people[i]["name"] for i in dict.fromkeys(refs))

    def summary(self):
        T = self.t
        return combine(
            T(scopes[self.o.scope]),
            f"{len(self.people)} " + T("people|personen"),
            f"{len(self.families)} " + T("families|gezinnen"),
            f"{len(self.hidden)} " + T("protected|afgeschermd"),
            f"{len(self.docs)} " + T("documents|documenten"),
        )
