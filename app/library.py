from .forms import *
from .archive import *
from .viewer import Viewer
from PySide6.QtGui import QColor
from PySide6.QtCore import QUrl
from .kinship import consolidate, repeats


def readable(tree, key):
    owner = tree.find(key.split("/")[0])
    if not owner:
        return t("Unknown entry|Onbekende vermelding")
    parts = [name(tree, owner)]
    if owner.tag in ("INDI", "FAM"):
        parts.append(event(owner, "BIRT" if owner.tag == "INDI" else "MARR"))
    for part in key.split("/")[1:]:
        tag, num = part.split(":")
        parts.append(
            t(
                events.get(
                    tag,
                    {
                        "NAME": "Name|Naam",
                        "SEX": "Sex|Geslacht",
                        "SOUR": "Citation|Citatie",
                    }.get(tag, "Detail"),
                )
            )
            + " "
            + num
        )
    return join(parts)


def options(tree, alltypes=False):
    for r in ordered(tree):
        if not r.id or tree.find(r.id) != r:
            continue
        if r.tag in ("INDI", "FAM"):
            yield r.id, readable(tree, r.id)
            for key, n in addresses(r):
                if n != r and n in r.kids and n.tag in set(events) | {"NAME", "SEX"}:
                    yield key, readable(tree, key)
        elif alltypes and r.tag == "SOUR":
            yield r.id, t("Source|Bron") + " · " + name(tree, r)


def targets(p, tree, docs=True):
    yield from options(tree, True)
    if docs:
        for x, v in workspace(p.marks)["documents"].items():
            yield x, t("Document") + " · " + v["title"]
        for level, i, msg, detail, key in p.results:
            yield (
                "finding:" + key,
                t("Finding|Bevinding")
                + " · "
                + t(msg)
                + " · "
                + name(tree, tree.roots[i]),
            )
        for r in ordered(tree):
            if r.tag in ("INDI", "FAM") and r.id:
                for key, n in addresses(r):
                    if n.tag == "SOUR":
                        yield (
                            key,
                            readable(tree, key)
                            + " · "
                            + name(tree, tree.find(n.value)),
                        )


def select(bar, values, key=""):
    c = QComboBox()
    c.setEditable(True)
    c.setInsertPolicy(QComboBox.NoInsert)
    c.addItem(t("Select…|Kies…"), "")
    for x, s in values:
        c.addItem(s, x)
    if key and c.findData(key) < 0:
        c.addItem(t("Previous link|Eerdere koppeling"), key)
    c.setCurrentIndex(max(0, c.findData(key)))
    c.completer().setFilterMode(Qt.MatchContains)
    c.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
    bar.addWidget(c, 1)
    return c


def kind_label(value):
    return next((t(s) for s in types if s.split("|")[0] == value), value or "—")


class Entry(QDialog):
    def __init__(self, parent, caption):
        super().__init__(parent)
        self.p = parent.p
        self.tree = parent.tree
        self.setWindowTitle(t(caption))
        self.resize(810, 730)
        self.fields = {}
        box = QVBoxLayout(self)
        box.setContentsMargins(22, 16, 22, 18)
        heading(box, t(caption))
        self.body = scroll(box)
        self.msg = label(box, "", "color:#c06c23")
        self.bar = row(box)
        button(self.bar, "Cancel|Annuleren", self.reject)
        self.bar.addStretch()
        primary(self.bar, "Save Changes|Wijzigingen opslaan", self.apply)

    def inputs(self, g, labels, values):
        for k, caption in labels.items():
            b = pairrow(g, t(caption))
            v = values.get(k, "")
            if k in (
                "NOTE",
                "TEXT",
                "notes",
                "description",
                "research",
                "reason",
                "conflict",
                "transcript",
            ):
                w = QPlainTextEdit()
                w.setPlainText(v)
                w.setFixedHeight(86)
            else:
                w = QLineEdit()
                w.setMaxLength(max(len(v), 65535))
                w.setText(v)
            b.addWidget(w, 1)
            self.fields[k] = w

    def values(self):
        return {
            k: w.text() if isinstance(w, QLineEdit) else w.toPlainText()
            for k, w in self.fields.items()
        }

    def apply(self):
        try:
            self.save()
            self.accept()
        except (ValueError, OSError) as exc:
            self.msg.setText(t(str(exc)))


class Source(Entry):
    def __init__(self, w, x=""):
        super().__init__(
            w, "Edit source|Bron bewerken" if x else "New source|Nieuwe bron"
        )
        self.x = x
        r = self.tree.find(x)
        data = source_values(self.tree, r) if r else {}
        box = self.body
        g = section(box, t("Identification|Identificatie"))
        self.inputs(g, {"TITL": source_fields["TITL"]}, data)
        self.typ = select(
            pairrow(g, t("Source type|Brontype")),
            [(v.split("|")[0], t(v)) for v in types],
            data.get("_TYPE", ""),
        )
        self.inputs(
            g,
            {k: source_fields[k] for k in ("AUTH", "REPO", "PUBL", "_PUBDATE", "REFN")},
            data,
        )
        g = section(box, t("Archive and access|Archief en toegang"))
        self.inputs(g, dict(list(source_fields.items())[6:]), data)
        label(
            box,
            t(
                "Extra fields use custom tags. Other programs may hide them.|Extra velden gebruiken aangepaste tags. Andere programma’s kunnen ze verbergen."
            ),
        )

    def save(self):
        self.x = save_source(
            self.p, self.x, self.values() | {"_TYPE": chosen(self.typ)}
        )


class Cite(Entry):
    def __init__(self, w, x="", addr="", existing=False):
        super().__init__(
            w,
            "Edit citation|Citatie bewerken"
            if existing
            else "New citation|Nieuwe citatie",
        )
        self.existing = existing
        self.x = x
        self.addr = addr
        g = section(
            self.body, t("Connect evidence to a claim|Bewijs aan een bewering koppelen")
        )
        if existing:
            label(
                g, name(self.tree, self.tree.find(x)) + "\n" + readable(self.tree, addr)
            ).setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
            values = citation_values(location(self.tree, addr))
        else:
            self.source = select(
                pairrow(g, t("Source|Bron")),
                [(r.id, name(self.tree, r)) for r in self.tree.kind("SOUR")],
                x,
            )
            self.dest = select(
                pairrow(g, t("Person, family or event|Persoon, gezin of feit")),
                options(self.tree),
                addr,
            )
            values = {}
        self.inputs(g, cite_fields, values)
        self.quality = select(
            pairrow(g, t("Citation quality|Bronkwaliteit")),
            list(
                zip(
                    "0123",
                    map(
                        t,
                        [
                            "Unreliable|Onbetrouwbaar",
                            "Questionable|Twijfelachtig",
                            "Secondary evidence|Secundair bewijs",
                            "Direct evidence|Direct bewijs",
                        ],
                    ),
                )
            ),
            values.get("QUAY", ""),
        )
        g.addStretch()
        label(
            self.body,
            t(
                "A citation records where information came from. Use Research to assess the claim separately.|Een citatie vermeldt de herkomst. Beoordeel de bewering apart in Onderzoek."
            ),
        )

    def save(self):
        if not self.existing:
            self.x = chosen(self.source)
            self.addr = chosen(self.dest)
        self.addr = save_citation(
            self.p,
            self.x,
            self.addr,
            self.values() | {"QUAY": chosen(self.quality)},
            self.existing,
        )


class Document(Entry):
    def __init__(self, w, key="", relocate=False):
        super().__init__(
            w,
            "Relocate File|Bestand terugvinden"
            if relocate
            else "Document details|Documentgegevens"
            if key
            else "Import document|Document importeren",
        )
        self.key = key
        self.file = None
        self.item = item = workspace(self.p.marks)["documents"].get(key, {})
        g = section(self.body, t("File location|Bestandslocatie"))
        self.path = label(
            g,
            str(document_path(self.p, item))
            if item
            else t(
                "Choose a local image, PDF or text file.|Kies een lokale afbeelding, PDF of tekst."
            ),
        )
        self.relocating = relocate
        if not key or relocate:
            button(g, "Choose file…|Bestand kiezen…", self.pick)
        self.storage = combo(
            g,
            [
                "Link external file|Extern bestand koppelen",
                "Copy into project folder|Kopiëren naar projectmap",
            ],
        )
        self.storage.setCurrentIndex(int(item.get("managed", False)))
        self.storage.setEnabled(not key or relocate)
        label(
            g,
            t(
                "A link needs the original location. A copy travels with the .documents folder beside your project. Originals stay untouched.|Een koppeling gebruikt de originele locatie. Verplaats een kopie samen met de .documents-map naast het project. Originelen blijven intact."
            ),
        )
        self.same = label(g, "", "color:#b77523")
        self.inputs(
            self.body,
            {
                "title": "Document title|Documenttitel",
                "description": "Description|Beschrijving",
                "type": "Document type|Documenttype",
                "date": "Date|Datum",
            },
            item,
        )
        g = section(
            self.body,
            t(
                "Associated people, families and sources|Gekoppelde personen, gezinnen en bronnen"
            ),
        )
        self.associations = []
        self.links = QVBoxLayout()
        g.addLayout(self.links)
        self.linkoptions = [
            (r.id, readable(self.tree, r.id))
            for r in ordered(self.tree)
            if r.tag in ("SOUR", "INDI", "FAM") and r.id
        ]
        for x in item.get("links", []) or [""]:
            self.addlink(x)
        button(g, "+ Add link|+ Koppeling toevoegen", self.addlink)
        self.inputs(
            self.body,
            {
                "transcript": "Transcription|Transcriptie",
                "notes": "Research notes|Onderzoeksnotities",
            },
            item,
        )

    def addlink(self, x=""):
        self.associations.append(select(row(self.links), self.linkoptions, x))

    def pick(self):
        file = QFileDialog.getOpenFileName(
            self,
            self.windowTitle(),
            "",
            "Documents (" + " ".join("*" + x for x in sorted(extensions)) + ")",
        )[0]
        if file:
            self.setfile(file)

    def setfile(self, file):
        self.file = file
        self.path.setText(str(file))
        if not self.fields["title"].text():
            self.fields["title"].setText(Path(file).stem)
        sha = digest(file)
        same = [
            d["title"]
            for k, d in workspace(self.p.marks)["documents"].items()
            if k != self.key and d["sha"] == sha
        ]
        self.same.setText(
            t("Identical file already linked · |Identiek bestand al gekoppeld · ")
            + join(same)
            if same
            else ""
        )

    def save(self):
        values = self.values()
        if self.relocating and not self.file:
            raise ValueError("Choose a replacement location.|Kies de nieuwe locatie.")
        if not values["title"].strip():
            raise ValueError("Enter a title.|Vul een titel in.")
        values["links"] = list(
            dict.fromkeys(filter(None, map(chosen, self.associations)))
        )
        self.key = save_document(
            self.p, self.key, values, self.file, bool(self.storage.currentIndex())
        )


class Research(Entry):
    def __init__(self, w, category, key="", target=""):
        task = category == "tasks"
        super().__init__(
            w,
            "Research task|Onderzoekstaak"
            if task
            else "Evidence assessment|Bewijsbeoordeling",
        )
        self.category = category
        self.key = key
        d = workspace(self.p.marks)[category].get(key, {})
        g = section(
            self.body,
            t(
                "Research question|Onderzoeksvraag"
                if task
                else "Assess the evidence independently|Beoordeel het bewijs afzonderlijk"
            ),
        )
        self.target = select(
            pairrow(g, t("Linked to|Gekoppeld aan")),
            targets(self.p, self.tree),
            d.get("target", target),
        )
        self.inputs(g, {"title": "Title|Titel"}, d)
        self.status = combo(pairrow(g, "Status"), statuses if task else assessments)
        self.status.setCurrentIndex(d.get("status", 0))
        if task:
            self.priority = combo(
                pairrow(g, t("Priority|Prioriteit")),
                ["Low|Laag", "Normal|Normaal", "High|Hoog"],
            )
            self.priority.setCurrentIndex(d.get("priority", 1))
            self.inputs(
                g,
                {
                    "description": "Description|Beschrijving",
                    "notes": "Research notes|Onderzoeksnotities",
                    "links": "Relevant links|Relevante links",
                },
                d,
            )
            label(
                g,
                t("Created|Aangemaakt")
                + " · "
                + d.get("created", today())
                + "      "
                + t("Completed|Voltooid")
                + " · "
                + (d.get("completed") or "—"),
            )
        else:
            self.inputs(
                g,
                {
                    "reason": "Reasoning|Onderbouwing",
                    "conflict": "Conflicting information|Strijdige informatie",
                    "date": "Verification date|Controledatum",
                    "notes": "Researcher notes|Onderzoekersnotities",
                },
                d,
            )
        label(
            self.body,
            t(
                "Saved in the project only. This does not change validation results.|Alleen in het project opgeslagen. Dit verandert geen validatieresultaten."
            ),
        )

    def save(self):
        values = self.values()
        if not values["title"].strip():
            raise ValueError("Enter a title.|Vul een titel in.")
        values.update(
            status=self.status.currentIndex(),
            target=chosen(self.target),
            caption=self.target.currentText(),
        )
        if self.category == "tasks":
            values.update(priority=self.priority.currentIndex())
        self.key = update(
            self.p,
            self.category,
            self.key,
            values,
            self.windowTitle() + " · " + values["title"],
        )


class Library:
    def __init__(self, w, box, mode):
        self.w = w
        self.mode = mode
        self.tree = w.tree
        self.p = w.p
        self.data = workspace(self.p.marks)
        bar = row(box)
        self.search = QLineEdit()
        self.search.setPlaceholderText(
            t(
                "Search titles, people, text and notes…|Zoek titels, personen, tekst en notities…"
            )
        )
        bar.addWidget(self.search, 1)
        self.filter = combo(
            bar,
            ["All|Alles"]
            + {
                "sources": types,
                "documents": [
                    "Managed|Beheerd",
                    "External|Extern",
                    "Missing|Ontbreekt",
                ],
                "tasks": statuses,
                "evidence": assessments,
                "checks": severity,
            }[mode],
        )
        tools = row(box)
        if mode == "sources":
            primary(tools, "+ New source|+ Nieuwe bron", lambda: self.show(Source(w)))
            button(tools, "Edit source|Bron bewerken", self.edit)
            button(
                tools,
                "+ Citation|+ Citatie",
                lambda: self.show(Cite(w, self.selected() or "")),
            )
            button(tools, "Delete source|Bron verwijderen", self.delete)
        elif mode == "documents":
            primary(
                tools,
                "+ Import document|+ Document importeren",
                lambda: self.show(Document(w)),
            )
            button(tools, "Open viewer|Open viewer", self.edit)
            button(
                tools,
                "Edit details|Gegevens bewerken",
                lambda: self.selected() and self.show(Document(w, self.selected())),
            )
            button(
                tools,
                "Relocate File|Bestand terugvinden",
                lambda: (
                    self.selected() and self.show(Document(w, self.selected(), True))
                ),
            )
        elif mode == "checks":
            label(
                tools,
                t(
                    "Research recommendations are separate from technical errors.|Onderzoeksadviezen staan los van technische fouten."
                ),
            )
            button(tools, "Refresh|Vernieuwen", self.populate)
        else:
            primary(
                tools,
                "+ New task|+ Nieuwe taak"
                if mode == "tasks"
                else "+ Assess evidence|+ Bewijs beoordelen",
                lambda: self.show(Research(w, mode)),
            )
            button(tools, "Edit|Bewerken", self.edit)
        tools.addStretch()
        for title, m in (
            [("Sources|Bronnen", "sources"), ("Source checks|Broncontrole", "checks")]
            if mode in ("sources", "checks")
            else [("Tasks|Taken", "tasks"), ("Evidence|Bewijs", "evidence")]
            if mode != "documents"
            else []
        ):
            if m != mode:
                button(tools, title, lambda m=m: self.switch(m))
        self.table = self.grid(box)
        self.table.doubleClicked.connect(self.edit)
        self.info = label(box, "")
        if mode == "sources":
            b = row(box)
            heading(b, t("Citation Manager|Citatiebeheer"))
            b.addStretch()
            button(b, "Edit citation|Citatie bewerken", self.editcite)
            button(b, "Open record|Open vermelding", self.record)
            button(b, "Assess evidence|Bewijs beoordelen", self.assess)
            self.refs = self.grid(box)
            self.refs.doubleClicked.connect(self.editcite)
            self.table.itemSelectionChanged.connect(self.references)
        self.search.textChanged.connect(self.populate)
        self.filter.currentIndexChanged.connect(self.populate)
        self.populate()

    def grid(self, box):
        a = QTableWidget()
        box.addWidget(a, 1)
        a.setShowGrid(False)
        a.verticalHeader().hide()
        a.setSelectionBehavior(QAbstractItemView.SelectRows)
        a.setSelectionMode(QAbstractItemView.SingleSelection)
        a.setEditTriggers(QAbstractItemView.NoEditTriggers)
        a.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        a.verticalHeader().setMinimumSectionSize(45)
        a.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        return a

    def fill(self, a, headers, rows):
        a.blockSignals(True)
        a.clear()
        a.setColumnCount(len(headers))
        a.setHorizontalHeaderLabels(list(map(t, headers)))
        a.setRowCount(len(rows))
        for i, (_, vals) in enumerate(rows):
            for j, v in enumerate(vals):
                cell = QTableWidgetItem(str(v or "—"))
                cell.setToolTip(str(v))
                a.setItem(i, j, cell)
        if rows:
            a.selectRow(0)
        a.blockSignals(False)

    def selected(self):
        i = self.table.currentRow()
        if 0 <= i < len(self.rows):
            return self.rows[i][0]

    def switch(self, mode):
        self.w.sectionMode = mode
        self.w.refresh()

    def show(self, d):
        if d.exec():
            self.w.refresh()

    def populate(self, *args):
        m = self.mode
        rows = []
        q = self.search.text().casefold()
        f = self.filter.currentIndex()

        def add(key, vals, index=0, more=""):
            if (not f or f == index) and q in (str(vals) + str(more)).casefold():
                rows.append((key, vals))

        if m == "sources":
            heads = [
                "Source title|Brontitel",
                "Type",
                "Repository|Archief",
                "Reference|Referentie",
            ]
            for r in self.tree.kind("SOUR"):
                v = source_values(self.tree, r)
                typ = kind_label(v["_TYPE"])
                add(
                    r.id,
                    [v["TITL"], typ, v["REPO"], v["REFN"]],
                    self.filter.findText(typ),
                    v,
                )
        elif m == "documents":
            heads = [
                "Document",
                "Type",
                "Location|Locatie",
                "Transcription|Transcriptie",
                "File|Bestand",
            ]
            hashes = [v["sha"] for v in self.data[m].values()]
            for key, d in self.data[m].items():
                path = document_path(self.p, d)
                idx = 3 if not path.is_file() else 1 if d["managed"] else 2
                add(
                    key,
                    [
                        d["title"],
                        d.get("type") or path.suffix,
                        self.filter.itemText(idx),
                        t("Available|Aanwezig") if d.get("transcript") else "—",
                        d.get("filename", path.name)
                        + (
                            t(" · Identical| · Identiek")
                            if hashes.count(d["sha"]) > 1
                            else ""
                        ),
                    ],
                    idx,
                    d,
                )
        elif m == "checks":
            heads = ["Level|Niveau", "Check|Controle", "Record", "Detail"]
            for level, msg, x, detail in research_checks(self.p, self.tree, events):
                r = self.tree.find(x)
                add(
                    (x, detail),
                    [
                        t(severity[level]),
                        t(msg),
                        name(self.tree, r) if r else detail,
                        readable(self.tree, detail)
                        if "/" in detail and location(self.tree, detail)
                        else Path(detail).name
                        if msg.startswith("Missing media")
                        else "",
                    ],
                    level + 1,
                )
        else:
            heads = [
                "Title|Titel",
                "Status",
                "Linked to|Gekoppeld aan",
                "Priority|Prioriteit"
                if m == "tasks"
                else "Verification date|Controledatum",
            ]
            for k, d in self.data[m].items():
                add(
                    k,
                    [
                        d["title"],
                        t((statuses if m == "tasks" else assessments)[d["status"]]),
                        d.get("caption"),
                        t(["Low|Laag", "Normal|Normaal", "High|Hoog"][d["priority"]])
                        if m == "tasks"
                        else d.get("date"),
                    ],
                    d["status"] + 1,
                    d,
                )
        self.rows = rows
        self.fill(self.table, heads, rows)
        self.info.setText(
            str(len(rows))
            + "   ·   "
            + t("Double-click to open|Dubbelklik om te openen")
        )
        if m == "sources":
            self.references()

    def references(self):
        x = self.selected()
        self.cited = []
        for r, key, n in citations(self.tree, x) if x else []:
            self.cited.append(
                (
                    (r, key),
                    [
                        readable(self.tree, key),
                        n.val("PAGE"),
                        n.val("_ENTRY"),
                        n.val("NOTE"),
                    ],
                )
            )
        self.fill(
            self.refs,
            [
                "Record and claim|Vermelding en feit",
                "Page|Pagina",
                "Entry|Nummer",
                "Notes|Notities",
            ],
            self.cited,
        )
        if x:
            self.info.setText(
                f"{len(self.cited)} "
                + t("citations for |citaties voor ")
                + name(self.tree, self.tree.find(x))
            )

    def currentcite(self):
        i = self.refs.currentRow()
        if i >= 0:
            return self.cited[i][0]

    def editcite(self):
        if self.currentcite():
            self.show(Cite(self.w, self.selected(), self.currentcite()[1], True))

    def assess(self):
        if self.selected():
            self.show(
                Research(
                    self.w,
                    "evidence",
                    target=self.currentcite()[1]
                    if self.currentcite()
                    else self.selected(),
                )
            )

    def record(self):
        if self.currentcite():
            r = self.currentcite()[0]
            self.show(
                Form(self.w, r.i) if r.tag in ("INDI", "FAM") else Editor(self.w, r.i)
            )

    def delete(self):
        if (
            self.selected()
            and QMessageBox.question(
                self.w,
                "GeneaCheck",
                t(
                    "Remove this source and all its fields?|Deze bron met alle velden verwijderen?"
                ),
            )
            == QMessageBox.Yes
        ):
            try:
                delete_source(self.p, self.selected())
                self.w.refresh()
            except ValueError as exc:
                self.info.setText(t(str(exc)))

    def edit(self, *args):
        k = self.selected()
        m = self.mode
        if not k:
            return
        if m == "sources":
            self.show(Source(self.w, k))
        elif m == "documents":
            try:
                Viewer(self.w, self.p, k).exec()
                self.w.refresh()
            except Exception as exc:
                self.info.setText(
                    t(
                        "Cannot display file. Check its location or format.|Controleer bestandslocatie of indeling."
                    )
                    + " "
                    + str(exc)
                )
        elif m == "checks":
            x, key = k
            r = self.tree.find(x)
            if x in self.data["documents"]:
                self.show(Document(self.w, x, True))
            elif x in self.data["evidence"]:
                self.show(Research(self.w, "evidence", x))
            elif r and r.tag == "SOUR":
                self.show(Source(self.w, x))
            elif r and r.tag in ("INDI", "FAM"):
                self.show(Form(self.w, r.i))
        else:
            self.show(Research(self.w, m, k))
