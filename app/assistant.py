from .widgets import *
from .forms import primary, heading
from . import ai, research as r
from .tree import Tree
from datetime import date
import json, base64, copy
from PySide6.QtCore import QByteArray, QBuffer, QIODevice
from PySide6.QtGui import QImage


def options(items):
    c = QComboBox()
    c.addItems(items)
    return c


def plain(value):
    w = QPlainTextEdit()
    w.setReadOnly(True)
    w.setPlainText(value)
    return w


def dialog(parent, title):
    d = QDialog(parent)
    d.setStyleSheet(
        "QListWidget::item{padding:7px} QPlainTextEdit{padding:9px;border:1px solid #76989b;border-radius:6px}"
    )
    d.setWindowTitle(t(title))
    d.resize(920, 660)
    box = QVBoxLayout(d)
    heading(box, t(title))
    return d, box


def confirm(parent, title, text, action, warning=""):
    d, b = dialog(parent, title)
    b.addWidget(plain(text))
    if warning:
        ack = QCheckBox(t(warning))
        b.addWidget(ack)
    bar = row(b)
    button(bar, "Cancel|Annuleren", d.reject)
    go = primary(bar, action, d.accept)
    if warning:
        go.setEnabled(False)
        ack.toggled.connect(go.setEnabled)
    return d.exec()


def run(parent, fn):
    try:
        return fn()
    except Exception as exc:
        msg = (
            str(exc)
            if type(exc) == ValueError
            else "Check input, provider and response format • Controleer invoer en antwoord"
        )
        m = QMessageBox(parent)
        m.setTextFormat(Qt.PlainText)
        m.setText(msg[:450])
        m.exec()


modes = [
    "Manual browser",
    "Official API",
    "Permitted web search",
    "Permitted direct retrieval",
    "Open dataset",
    "Imported document",
    "Imported GEDCOM",
    "User text",
]
provider = [
    ("name", "Name|Naam", ""),
    (
        "type",
        "Provider type|Providertype",
        ["OpenAI compatible", "Strata", "Unsloth", "Basalt", "RustingStrata"],
    ),
    ("url", "API base URL", ""),
    ("key", "API key • blank keeps existing|API-sleutel • leeg behoudt huidige", ""),
    ("clear", "Forget key|Sleutel vergeten", False),
    ("model", "Model", []),
    ("context", "Context", (512, 2000000, 8192)),
    ("tokens", "Output tokens", (1, 100000, 1200)),
    ("temperature", "Temperature|Temperatuur", (0, 2, 0.2)),
    ("timeout", "Timeout (s)", (1, 1800, 90)),
    ("vision", "Vision|Beelden", False),
    ("stream", "Streaming capability|Streaming beschikbaar", False),
    ("tools", "Tool capability|Tools beschikbaar", False),
]
source = [
    ("name", "Name|Naam", ""),
    ("url", "Website", ""),
    ("description", "Description|Beschrijving", ""),
    ("region", "Region|Regio", ""),
    ("period", "Period|Periode", ""),
    ("records", "Record types|Akten", ""),
    ("mode", "Access method|Toegang", modes),
    ("auth", "Login requirements|Aanmelding", ""),
    ("restrictions", "Restrictions|Beperkingen", ""),
    ("enabled", "Enabled|Actief", True),
]


class Fields:
    def __init__(self, box, schema, data):
        self.controls = {}
        self.read = {}
        f = QFormLayout()
        box.addLayout(f)
        for key, label, spec in schema:
            v = data.get(key)
            if isinstance(spec, list):
                w = options(spec)
                if not spec:
                    w.setEditable(True)
                if v:
                    w.setCurrentText(v)
                read = w.currentText
            elif isinstance(spec, tuple):
                w = QDoubleSpinBox() if key == "temperature" else QSpinBox()
                w.setRange(*spec[:2])
                w.setValue(spec[2] if v is None else v)
                read = w.value
            elif isinstance(spec, bool):
                w = QCheckBox()
                w.setChecked(spec if v is None else v)
                read = w.isChecked
            else:
                w = QLineEdit(v or spec)
                if key == "key":
                    w.setEchoMode(QLineEdit.Password)
                read = w.text
            f.addRow(t(label), w)
            self.controls[key] = w
            self.read[key] = read

    def values(self):
        return {k: get() for k, get in self.read.items()}


class Manager(QDialog):
    def __init__(self, parent, providers=True):
        super().__init__(parent)
        self.providers = providers
        self.setStyleSheet("QListWidget::item{padding:10px;color:white}")
        self.group = "providers" if providers else "sources"
        self.items = ai.config(self.group, [] if providers else ai.defaults)
        self.resize(990, 760)
        b = QVBoxLayout(self)
        title = t(
            "AI Providers|AI-providers"
            if providers
            else "Research Sources|Onderzoeksbronnen"
        )
        self.setWindowTitle(title)
        heading(b, title)
        split = QHBoxLayout()
        b.addLayout(split)
        self.list = QListWidget()
        self.list.setMaximumWidth(255)
        split.addWidget(self.list)
        self.right = QVBoxLayout()
        split.addLayout(self.right, 1)
        self.list.currentRowChanged.connect(self.load)
        bar = row(b)
        for label, fn in [
            ("Add|Toevoegen", lambda: self.list.setCurrentRow(-1)),
            ("Remove|Verwijderen", self.remove),
            ("Set as default|Als standaard", lambda: self.save(True)),
            ("Save changes|Wijzigingen opslaan", self.save),
            ("Close|Sluiten", self.reject),
        ]:
            button(bar, label, lambda fn=fn: run(self, fn))
        self.refresh(0)

    def refresh(self, i):
        self.list.blockSignals(True)
        self.list.clear()
        self.list.addItems(
            [("★  " if not j else "") + x["name"] for j, x in enumerate(self.items)]
        )
        self.list.setCurrentRow(i)
        self.list.blockSignals(False)
        self.load(self.list.currentRow())

    def load(self, i):
        if self.right.count():
            self.right.takeAt(0).widget().deleteLater()
        pane = QWidget()
        self.right.addWidget(pane)
        b = QVBoxLayout(pane)
        self.old = self.items[i] if i >= 0 else {}
        self.fields = Fields(b, provider if self.providers else source, self.old)
        if self.providers:
            bar = row(b)
            for s, test in [
                ("Test connection|Verbinding testen", True),
                ("Discover / refresh models|Modellen vernieuwen", False),
            ]:
                button(bar, s, lambda test=test: run(self, lambda: self.probe(test)))
            b.addWidget(
                QLabel(
                    t(
                        "List probe only • Tools and streaming stay off|Alleen modellenlijst • Tools en streaming blijven uit"
                    )
                )
            )
        else:
            b.addWidget(
                QLabel(
                    t(
                        "Only Open Archives supports Official API here.|Alleen Open Archives ondersteunt hier Official API."
                    )
                )
            )
            button(
                b,
                "Open website",
                lambda: run(self, lambda: ai.ManualSource(self.values()).open()),
            )
        b.addStretch()

    def values(self):
        v = self.fields.values()
        if self.providers or v["url"]:
            ai.local(v["url"])
        if self.providers:
            key = v.pop("key").strip()
            clear = v.pop("clear")
            r.require(
                not any(ord(ch) < 32 for ch in key) and (not key or key not in str(v)),
                "Invalid key",
            )
            v["secret"] = (
                ai.protect(key)
                if key
                else self.old.get("secret", "")
                if not clear and v["url"] == self.old.get("url")
                else ""
            )
        return v

    def probe(self, test):
        ids = ai.models(ai.request(self, self.values()))
        if not test:
            c = self.fields.controls["model"]
            c.clear()
            c.addItems(ids)
        QMessageBox.information(self, "GET /models", str(len(ids)) + " models")

    def remove(self):
        i = self.list.currentRow()
        if (
            i >= 0
            and QMessageBox.question(self, "Remove", "Remove / Verwijderen?")
            == QMessageBox.Yes
        ):
            self.items.pop(i)
            ai.config(self.group, save=self.items)
            self.refresh(0)

    def save(self, first=False):
        v = self.values()
        r.require(v["name"].strip(), "Name required")
        i = self.list.currentRow()
        if i >= 0:
            self.items.pop(i)
        i = 0 if first else len(self.items) if i < 0 else i
        self.items.insert(i, v)
        ai.config(self.group, save=self.items)
        self.refresh(i)


goals = "Parents|Ouders;Grandparents|Grootouders;Ancestors|Voorouders;Spouse or partner|Partner;Children|Kinderen;Siblings|Broers en zussen;Birth|Geboorte;Baptism|Doop;Marriage|Huwelijk;Death|Overlijden;Burial|Begrafenis;Verify facts|Feiten toetsen;Investigate conflicts|Conflicten onderzoeken;Missing sources|Ontbrekende bronnen;Custom question|Eigen vraag".split(
    ";"
)


def launch(w, target="", doc=None):
    before = w.p.head
    d, b = dialog(doc or w, "AI Research Assistant|AI-onderzoeksassistent")
    d.resize(
        min(1180, d.screen().availableGeometry().width() - 60),
        min(830, d.screen().availableGeometry().height() - 80),
    )
    grid = QHBoxLayout()
    content = QWidget()
    content.setLayout(grid)
    area = QScrollArea()
    area.setWidgetResizable(True)
    area.setWidget(content)
    b.addWidget(area, 1)
    left, right = QVBoxLayout(), QVBoxLayout()
    grid.addLayout(left, 2)
    grid.addLayout(right, 3)
    p = w.p
    tree = Tree(p)
    from .graph import selectPerson
    from .forms import chosen

    who = selectPerson(left, tree, target)
    who.setObjectName("researchPerson")
    left.addWidget(QLabel(t("Research objectives|Onderzoeksdoelen")))
    objectives = QListWidget()
    for j, g in enumerate(goals):
        item = QListWidgetItem(t(g), objectives)
        item.setCheckState(Qt.Checked if j == 11 else Qt.Unchecked)
    left.addWidget(objectives)
    question = QLineEdit()
    question.setPlaceholderText(t("Custom question|Eigen vraag"))
    left.addWidget(question)
    scope = options(
        [
            t(a)
            for a in [
                "Selected only|Alleen selectie",
                "Immediate family|Direct gezin",
                "2 generations|2 generaties",
                "3 generations|3 generaties",
                "Custom depth|Eigen diepte",
            ]
        ]
    )
    scope.setCurrentIndex(1)
    bar = row(left)
    bar.addWidget(scope)
    depth = QSpinBox()
    depth.setRange(1, 8)
    depth.setEnabled(False)
    scope.currentIndexChanged.connect(lambda i: depth.setEnabled(i == 4))
    bar.addWidget(depth)
    living = QCheckBox(t("Include possibly living people|Mogelijk levenden opnemen"))
    notes = QCheckBox(t("Include personal notes|Persoonlijke notities opnemen"))
    remote = QCheckBox(t("Allow remote processing|Externe verwerking toestaan"))
    for c in (living, notes, remote):
        left.addWidget(c)
    providers = ai.config("providers")
    providerBox = options(
        [
            ("Local" if ai.local(v["url"]) else "Remote")
            + " • "
            + v["name"]
            + " / "
            + v["model"]
            for v in providers
        ]
    )
    if not providers:
        providerBox.addItem(t("Configure AI in Settings|Stel AI in bij Instellingen"))
    left.addWidget(providerBox)
    sources = [x for x in ai.config("sources", ai.defaults) if x["enabled"]]
    src = options([x["name"] for x in sources])

    def selected():
        r.require(src.currentIndex() >= 0, "Enable a research source")
        return sources[src.currentIndex()]

    bar = row(right)
    src.setToolTip(
        t(
            "Selected website only. No search has been performed by selecting it.|Alleen gekozen website. Selecteren voert geen zoekopdracht uit."
        )
    )
    bar.addWidget(src)
    button(
        bar, "Open website", lambda: run(d, lambda: ai.ManualSource(selected()).open())
    )

    def search():
        n = r.person(tree, chosen(who))
        terms = [n.val("NAME").replace("/", "")]
        terms.extend(
            " ".join([a.tag, a.val("DATE"), a.val("PLAC")])
            for a in n.kids
            if a.tag in ("BIRT", "BAPM", "DEAT", "BURI")
        )
        terms.extend(
            objectives.item(i).text()
            for i in range(len(goals))
            if objectives.item(i).checkState() == Qt.Checked
        )
        terms.extend([question.text(), selected().get("restrictions", "")])
        confirm(
            d,
            "Manual search • nothing sent|Handmatig zoeken • niets verstuurd",
            "\n".join(terms),
            "OK",
        )

    button(bar, "Prepare search|Zoekopdracht", lambda: run(d, search))

    trace = {}

    def operation(status, raw="", data=None, evidence_record=None):
        target = chosen(who)
        if not target:
            return
        from uuid import uuid4

        e = dict(
            name="",
            reference="",
            access="",
            url="",
            text="",
            method="none",
            selected=src.currentText(),
            website=sources[src.currentIndex()]["url"]
            if src.currentIndex() >= 0
            else "",
        )
        e["class"] = ""
        if status in ("empty", "filtered"):
            e.update(method="search", access=str(date.today()))
        e = evidence_record or e
        item = dict(
            target=target,
            claim=dict.fromkeys(r.fields, "") | {"kind": "hypothesis"},
            evidence=e,
            status="Pending",
            operationOutcome=status,
            operation=uuid4().hex,
            researchDate=str(date.today()),
            raw=raw,
            submitted=data or {},
            objectives=[
                objectives.item(i).text()
                for i in range(len(goals))
                if objectives.item(i).checkState() == Qt.Checked
            ],
            question=question.text(),
        )
        from .discoveries import outcomes

        if confirm(
            d,
            "Research outcome|Onderzoeksuitkomst",
            t(outcomes[status]),
            "Save for review|Bewaren voor beoordeling",
        ):
            r.review(p, p.marks.get("_discoveries", []) + [item])
            d.accept()

    def lookup():
        adapter = ai.OpenArchives(selected())
        query, ok = QInputDialog.getText(
            d,
            "Open Archives",
            t(
                "Historical name only • no living people|Historische naam • geen levenden"
            ),
        )
        if not ok or not confirm(
            d,
            "External search|Externe zoekopdracht",
            "Open Archives • api.openarchieven.nl\n"
            + query
            + "\n"
            + t(
                "One name query, five results. No tree or notes.|Eén naam, vijf resultaten. Geen stamboom of notities."
            ),
            "Send once|Eenmaal versturen",
        ):
            return
        r.require(chosen(who), "Choose a person")
        try:
            hits = adapter.retrieve(d, query.strip())
        except Exception as exc:
            if str(exc) == "Cancelled":
                return operation("cancelled")
            if str(exc).startswith(("Enter", "Wait")):
                raise
            return operation("unavailable")
        if not hits:
            return operation("filtered" if adapter.returned else "empty")
        pop, box = dialog(
            d, "Open Archives • Index leads|Open Archives • Indexverwijzingen"
        )
        pick = options([hit[3].split("\n")[0] for hit in hits])
        box.addWidget(pick)
        details = plain("")
        box.addWidget(details)

        def display(i):
            details.setPlainText(hits[i][3] + "\n" + hits[i][2])

        pick.currentIndexChanged.connect(display)
        display(0)
        primary(
            box,
            "Replace draft with this lead|Concept vervangen door deze aanwijzing",
            pop.accept,
        )
        if pop.exec():
            title, record, url, excerpt = hits[pick.currentIndex()]
            reset(src.currentIndex())
            sourceFields.controls["name"].setText(title + " via Open Archives")
            sourceFields.controls["reference"].setText(record)
            sourceFields.controls["repository"].setText(title)
            sourceFields.controls["url"].setText(url)
            evidence.setPlainText(excerpt)
            trace.update(method="index", access=str(date.today()), repository=title)

    apiButton = button(
        right, "Search Open Archives|Zoek in Open Archieven", lambda: run(d, lookup)
    )
    apiButton.hide()
    sourceFields = Fields(
        right,
        [
            ("name", "Record title|Brontitel", ""),
            ("url", "Record URL|Record-URL", ""),
            ("repository", "Repository|Archief", ""),
            (
                "reference",
                "Archive • ID • register • page|Archief • ID • register • pagina",
                "",
            ),
            ("class", "Evidence|Bewijs", r.classes),
        ],
        {},
    )
    from .discoveries import classes

    evidence_type = sourceFields.controls["class"]
    for i, c in enumerate(r.classes):
        evidence_type.setItemText(i, t(c + "|" + classes[c]))
    sourceFields.read["class"] = lambda: r.classes[evidence_type.currentIndex()]
    evidence_type.setCurrentIndex(4)

    def reset(i):
        apiButton.setVisible(bool(i >= 0 and ai.OpenArchives.available(sources[i])))
        if i >= 0:
            sourceFields.controls["name"].clear()
            sourceFields.controls["url"].clear()
            sourceFields.controls["repository"].clear()
            trace.clear()
            sourceFields.controls["reference"].clear()
            sourceFields.controls["class"].setCurrentIndex(4)
            evidence.clear()
            attachment.clear()
            image.clear()

    evidence = QPlainTextEdit()
    evidence.setPlaceholderText(
        t(
            "Paste an authorized excerpt or transcription here.|Plak hier een toegestaan fragment of transcriptie."
        )
    )
    right.addWidget(evidence, 1)
    image = QLabel()
    right.addWidget(image)
    attachment = []
    evidence.textChanged.connect(trace.clear)
    for k in ("name", "url", "reference", "repository"):
        sourceFields.controls[k].textChanged.connect(trace.clear)
    src.currentIndexChanged.connect(reset)
    reset(src.currentIndex())

    def attach(path):
        img = QImage(str(path))
        r.require(not img.isNull(), "Invalid image")
        buf = QBuffer()
        buf.open(QIODevice.WriteOnly)
        r.require(img.scaledToWidth(min(1600, img.width())).save(buf, "JPEG", 88))
        attachment[:] = [
            "data:image/jpeg;base64," + base64.b64encode(buf.data().data()).decode()
        ]
        image.setTextFormat(Qt.PlainText)
        image.setText("JPEG • " + Path(path).name)

    def load():
        path = QFileDialog.getOpenFileName(
            d,
            "Evidence",
            "",
            "Evidence (*.txt *.md *.ged *.csv *.json *.png *.jpg *.jpeg *.tif *.tiff *.webp)",
        )[0]
        if path:
            from .viewer import text_file

            file = Path(path)
            r.require(file.stat().st_size < 20000000)
            sourceFields.controls["reference"].setText(file.name)
            if file.suffix.lower() in (".txt", ".md", ".ged", ".csv", ".json"):
                evidence.setPlainText(text_file(file))
            else:
                attach(file)

    if doc:
        personal = src.findText("Personal research")
        src.setCurrentIndex(personal)
        sourceFields.controls["name"].setText(doc.doc["title"])
        sourceFields.controls["url"].clear()
        sourceFields.controls["reference"].setText(doc.key)
        evidence.setPlainText(doc.trans.toPlainText())
        trace.update(method="project")
    bar = row(right)
    button(bar, "Load evidence|Bewijs laden", lambda: run(d, load))
    if doc:
        from .archive import document_path

        path = document_path(p, doc.doc)
        if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"):
            button(
                bar, "Attach scan|Scan toevoegen", lambda: run(d, lambda: attach(path))
            )
    button(
        bar,
        "Remove image|Afbeelding wissen",
        lambda: (attachment.clear(), image.clear()),
    )
    rights = QCheckBox(
        t(
            "I may store this excerpt and share selected data with this provider.|Ik mag dit opslaan en de selectie met deze provider delen."
        )
    )
    right.addWidget(rights)

    def analyze():
        target = chosen(who)
        r.require(
            target and rights.isChecked() and providers,
            "Select person, provider and permissions",
        )
        cfg = providers[providerBox.currentIndex()]
        r.require(
            ai.local(cfg["url"]) or remote.isChecked(), "Remote processing disabled"
        )
        e = sourceFields.values() | dict(
            access="",
            text=evidence.toPlainText(),
            method="manual"
            if evidence.toPlainText().strip() or attachment
            else "manual_required"
            if src.currentIndex() >= 0
            and sources[src.currentIndex()].get("url")
            and not ai.OpenArchives.available(sources[src.currentIndex()])
            else "local",
            selected=src.currentText(),
            website=sources[src.currentIndex()]["url"]
            if src.currentIndex() >= 0
            else "",
            image=image.text(),
        )
        e.update(trace)
        if e["url"]:
            ai.local(e["url"])
        data = dict(
            person=target,
            objectives=[
                objectives.item(i).text()
                for i in range(len(goals))
                if objectives.item(i).checkState() == Qt.Checked
            ],
            question=question.text(),
            context=r.context(
                p,
                target,
                depth.value() if depth.isEnabled() else scope.currentIndex(),
                living.isChecked(),
                notes.isChecked(),
            ),
            evidence=e["text"],
            classification=e["class"],
        )
        body = r.payload(cfg, data, attachment[0] if attachment else "")
        if not confirm(
            d,
            "Transmission preview|Verzendvoorbeeld",
            providerBox.currentText()
            + "\n"
            + cfg["url"]
            + "\n"
            + image.text()
            + "\n"
            + r.prompt
            + "\n"
            + json.dumps(data, ensure_ascii=False, indent=2),
            "Send once|Eenmaal versturen",
            "I checked all private content including attachments|Ik controleerde privégegevens en bijlagen",
        ):
            return
        from .discoveries import summary
        from uuid import uuid4

        op = uuid4().hex
        raw = ""
        try:
            result = ai.request(d, cfg, body)
            raw = result["choices"][0]["message"]["content"]
            if raw.strip().startswith("[") and json.loads(raw.strip()) == []:
                return operation(
                    "manual" if e["method"] == "manual_required" else "insufficient",
                    raw,
                    data,
                    e,
                )
            rows = r.extract(raw, target, e)
        except Exception as exc:
            return operation(
                "cancelled" if str(exc) == "Cancelled" else "failed", raw, data, e
            )
        for item in rows:
            item.update(
                objectives=data["objectives"],
                model=cfg["model"],
                question=data["question"],
                raw=raw,
                submitted=data,
                operation=op,
                researchDate=str(date.today()),
            )
        if confirm(
            d,
            "Unverified suggestions|Onbevestigde voorstellen",
            "\n\n".join(summary(x) for x in rows),
            "Save for review|Bewaren voor beoordeling",
        ):
            r.review(p, p.marks.get("_discoveries", []) + rows)
            d.accept()

    primary(b, "Preview request|Aanvraag bekijken", lambda: run(d, analyze))
    if d.exec():
        discover(w, doc)
    if before != p.head:
        w.refresh()


def discover(w, parent=None):
    p = w.p
    d, b = dialog(parent or w, "Research Discoveries|Onderzoeksvoorstellen")
    d.resize(
        min(1260, d.screen().availableGeometry().width() - 50),
        min(800, d.screen().availableGeometry().height() - 80),
    )
    workspace(w, d, b, True)
    before = p.head
    d.exec()
    if p.head != before:
        w.refresh()


def workspace(w, d, b, modal=False):
    from .discoveries import Results, record_url, report
    from PySide6.QtGui import QShortcut, QKeySequence

    p = w.p
    view = Results(d, p)
    b.addWidget(view, 1)

    def current():
        r.require(view.index() >= 0)
        return view.rows[view.index()]

    def edit(status):
        rows = copy.deepcopy(p.marks["_discoveries"])
        current()
        item = rows[view.index()]
        r.require(item["status"] != "Imported", "Already imported")
        if status in ("Accepted", "Pending"):
            modal, box = dialog(d, "Evidence comparison|Bewijs vergelijken")
            split = QHBoxLayout()
            box.addLayout(split)
            info = QTextBrowser()
            info.setHtml(report(view.tree, view.families, item))
            split.addWidget(info, 1)
            form = QVBoxLayout()
            split.addLayout(form, 1)
            fields = Fields(
                form,
                [("kind", "Type", r.kinds)]
                + [
                    (k, label, "")
                    for k, label in zip(
                        r.fields[1:],
                        [
                            "Value|Waarde",
                            "Date|Datum",
                            "Place|Plaats",
                            "",
                            "Identity|Identiteit",
                            "Conflict",
                            "Missing|Ontbreekt",
                            "Interpretation|Interpretatie",
                        ],
                    )
                    if k != "quote"
                ]
                + [
                    ("family", "Family|Gezin", ""),
                    (
                        "slot",
                        "Existing person's role|Rol bestaande persoon",
                        ["", "HUSB", "WIFE"],
                    ),
                    ("verification", "Corroboration beyond name|Bewijs naast naam", ""),
                ],
                item | item["claim"],
            )
            from .discoveries import labels
            from .ordering import ordered
            from .presentation import name, event

            kinds = fields.controls["kind"]
            for i, k in enumerate(r.kinds):
                kinds.setItemText(i, t(labels[k]))
            kinds.setEnabled(False)
            fields.read["kind"] = lambda: item["claim"]["kind"]
            slot = fields.controls["slot"]
            slot.setItemText(1, t("Father / partner|Vader / partner"))
            slot.setItemText(2, t("Mother / partner|Moeder / partner"))
            fields.read["slot"] = lambda: ["", "HUSB", "WIFE"][slot.currentIndex()]
            old = fields.controls["family"]
            family = QComboBox()
            family.addItem(t("New family|Nieuw gezin"), "")
            target = view.tree.find(item["target"])
            for f in ordered(view.tree, "FAM"):
                if (
                    f,
                    item["claim"]["kind"] in ("father", "mother", "sibling"),
                ) in view.families.links[target]:
                    family.addItem(name(view.tree, f) + "  " + event(f, "MARR"), f.id)
            family.setCurrentIndex(max(0, family.findData(item.get("family", ""))))
            layout = form.itemAt(0).layout()
            layout.replaceWidget(old, family)
            kind = item["claim"]["kind"]
            layout.setRowVisible(family, kind in r.kinds[1:6])
            layout.setRowVisible(slot, kind in ("child", "spouse"))
            fields.controls["verification"].setObjectName("verification")
            old.hide()
            fields.read["family"] = family.currentData
            accept = primary(box, "Confirm review|Beoordeling bevestigen", modal.accept)
            if status == "Accepted":
                check = QCheckBox(
                    t(
                        "I checked identity beyond names and verified this claim against the source.|Ik controleerde meer dan de naam en toetste dit aan de bron."
                    )
                )
                box.insertWidget(2, check)
                accept.setEnabled(False)
                check.toggled.connect(accept.setEnabled)
            if not modal.exec():
                return
            v = fields.values()
            for k in ("family", "slot", "verification"):
                item[k] = v.pop(k)
            item["claim"].update(v)
            item["anchor"] = r.person(Tree(p), item["target"]).val("NAME")
            if status == "Accepted":
                r.require(
                    r.grade(item).startswith("Supported")
                    and item["verification"].strip()
                    and not r.duplicate(view.tree, view.families, item)
                    and (kind != "sibling" or item["family"])
                    and (kind not in ("spouse", "child") or item["slot"]),
                    "Insufficient evidence or verification",
                )
        item["status"] = status
        r.review(p, rows)
        view.refresh(focus=view.index())

    def apply():
        indices = sorted(view.indices())
        plan = r.preview(p, indices)
        summary = "\n".join(plan[2]) + "\n" + plan[3]
        if confirm(
            d,
            "Controlled import preview|Importvoorbeeld",
            summary,
            "Approve import|Import goedkeuren",
            "Keep both after reviewing all warnings and duplicates|Na controle beide behouden"
            if plan[2]
            else "I verified these additions|Ik heb de aanvullingen gecontroleerd",
        ):
            r.commit(p, indices, plan, True, True)
            if modal:
                d.accept()
            else:
                w.refresh()

    def delete(mode):
        revision = p.head
        ids = r.removal(view.rows, mode, view.indices())
        if not ids:
            return
        msg = t(
            "Delete {0} research results? Imported facts and citations will stay. Undo restores these results.|{0} onderzoeksresultaten wissen? Geïmporteerde gegevens en bronvermeldingen blijven behouden. Ongedaan maken herstelt de resultaten."
        ).format(len(ids))
        if (
            QMessageBox.question(
                d,
                t(delete_labels[mode]),
                msg,
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            == QMessageBox.Yes
        ):
            r.delete_results(p, ids, revision)
            view.refresh()

    buttons = view.buttons
    buttons["open"] = button(
        view.actions,
        "Open source|Bron openen",
        lambda: run(
            d,
            lambda: ai.ManualSource(
                dict(enabled=True, url=record_url(current()["evidence"]))
            ).open(),
        ),
    )
    for key, label, status in [
        ("edit", "Edit proposal|Voorstel bewerken", "Pending"),
        ("accept", "Accept|Aanvaarden", "Accepted"),
        ("reject", "Reject|Afwijzen", "Rejected"),
    ]:
        buttons[key] = button(
            view.actions, label, lambda s=status: run(d, lambda: edit(s))
        )
    buttons["import"] = primary(
        view.actions, "Preview imports|Import bekijken", lambda: run(d, apply)
    )
    delete_labels = dict(
        selected="Delete selected|Selectie wissen",
        operation="Delete operation|Onderzoek wissen",
        rejected="Delete rejected|Afgewezen wissen",
        all="Delete all|Alles wissen",
    )
    for mode, label in delete_labels.items():
        buttons[mode] = button(
            view.deletions, label, lambda m=mode: run(d, lambda: delete(m))
        )
    a = view.table
    shortcut = QShortcut(QKeySequence.Delete, a)
    shortcut.setContext(Qt.WidgetShortcut)
    shortcut.activated.connect(buttons["selected"].click)

    def menu(pos):
        m = QMenu(a)
        for k in ("selected", "operation"):
            act = m.addAction(t(delete_labels[k]), buttons[k].click)
            act.setEnabled(buttons[k].isEnabled())
        m.exec(a.viewport().mapToGlobal(pos))

    a.setContextMenuPolicy(Qt.CustomContextMenu)
    a.customContextMenuRequested.connect(menu)
    view.refresh()
    return view


def selected_person(w):
    if w.page == 8:
        return w.tree.roots[w.graph.current].id
    if w.page in (1, 2, 3) and w.table.currentRow() >= 0:
        key = w.rows[w.table.currentRow()][0]
        if w.page == 3:
            key = key[0][1]
        n = w.tree.roots[key]
        return (
            n.id if n.tag == "INDI" else n.val("HUSB") or n.val("WIFE") or n.val("CHIL")
        )
    return ""
