from .i18n import reference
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
    button(bar, 'assistant.cancel', d.reject)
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
            if isinstance(exc, (ValueError, PermissionError))
            else 'assistant.check_input_provider_and_response_format'
        )
        m = QMessageBox(parent)
        m.setTextFormat(Qt.PlainText)
        m.setText((t("backup.write_failed") if isinstance(exc,OSError) and not isinstance(exc,PermissionError) else t(msg))[:450])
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
    ("name", 'assistant.name', ""),
    (
        "type",
        'assistant.provider_type',
        ["OpenAI compatible", "Strata", "Unsloth", "Basalt", "RustingStrata"],
    ),
    ("url", "API base URL", ""),
    ("key", 'assistant.api_key_blank_keeps_existing', ""),
    ("clear", 'assistant.forget_key', False),
    ("model", "Model", []),
    ("context", "Context", (512, 2000000, 8192)),
    ("tokens", "Output tokens", (1, 100000, 1200)),
    ("temperature", 'assistant.temperature', (0, 2, 0.2)),
    ("timeout", "Timeout (s)", (1, 1800, 90)),
    ("vision", 'assistant.vision', False),
    ("stream", 'assistant.streaming_capability', False),
    ("tools", 'assistant.tool_capability', False),
]
source = [
    ("name", 'assistant.name', ""),
    ("url", "Website", ""),
    ("description", 'assistant.description', ""),
    ("region", 'assistant.region', ""),
    ("period", 'assistant.period', ""),
    ("records", 'assistant.record_types', ""),
    ("mode", 'assistant.access_method', modes),
    ("auth", 'assistant.login_requirements', ""),
    ("restrictions", 'assistant.restrictions', ""),
    ("enabled", 'assistant.enabled', True),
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
                w = options([t(x) for x in spec] if spec is modes else spec)
                if not spec:
                    w.setEditable(True)
                if v:
                    w.setCurrentText(t(v) if spec is modes else v)
                read = (lambda w=w: modes[w.currentIndex()]) if spec is modes else w.currentText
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
                w = QLineEdit(t("ai.rights") if key=="restrictions" and v== "Check item rights before copying or sharing" else v or spec)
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
            'assistant.ai_providers'
            if providers
            else 'assistant.research_sources'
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
            ('assistant.add', lambda: self.list.setCurrentRow(-1)),
            ('assistant.remove', self.remove),
            ('assistant.set_as_default', lambda: self.save(True)),
            ('assistant.save_changes', self.save),
            ('assistant.close', self.reject),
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
                ('assistant.test_connection', True),
                ('assistant.discover_refresh_models', False),
            ]:
                button(bar, s, lambda test=test: run(self, lambda: self.probe(test)))
            b.addWidget(
                QLabel(
                    t(
                        'assistant.list_probe_only_tools_and_streaming_stay'
                    )
                )
            )
        else:
            b.addWidget(
                QLabel(
                    t(
                        'assistant.only_open_archives_supports_official_api_here'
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
        QMessageBox.information(self, "GET /models", t("ai.models").format(count=len(ids)))

    def remove(self):
        i = self.list.currentRow()
        if (
            i >= 0
            and QMessageBox.question(self, t("assistant.remove"), t("ai.remove_confirm"))
            == QMessageBox.Yes
        ):
            self.items.pop(i)
            ai.config(self.group, save=self.items)
            self.refresh(0)

    def save(self, first=False):
        v = self.values()
        r.require(v["name"].strip(), reference('message.name_required'))
        i = self.list.currentRow()
        if i >= 0:
            self.items.pop(i)
        i = 0 if first else len(self.items) if i < 0 else i
        self.items.insert(i, v)
        ai.config(self.group, save=self.items)
        self.refresh(i)


goals = 'assistant.parents;assistant.grandparents;assistant.ancestors;assistant.spouse_or_partner;assistant.children;assistant.siblings;assistant.birth;assistant.baptism;assistant.marriage;assistant.death;assistant.burial;assistant.verify_facts;assistant.investigate_conflicts;assistant.missing_sources;assistant.custom_question'.split(
    ";"
)


def launch(w, target="", doc=None):
    before = w.p.head
    d, b = dialog(doc or w, 'assistant.ai_research_assistant')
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
    left.addWidget(QLabel(t('assistant.research_objectives')))
    objectives = QListWidget()
    for j, g in enumerate(goals):
        item = QListWidgetItem(t(g), objectives)
        item.setCheckState(Qt.Checked if j == 11 else Qt.Unchecked)
    left.addWidget(objectives)
    question = QLineEdit()
    question.setPlaceholderText(t('assistant.custom_question'))
    left.addWidget(question)
    scope = options(
        [
            t(a)
            for a in [
                'assistant.selected_only',
                'assistant.immediate_family',
                'assistant.2_generations',
                'assistant.3_generations',
                'assistant.custom_depth',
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
    from . import privacy
    policy = privacy.load()
    living = QCheckBox(t('assistant.include_possibly_living_people'))
    living.setEnabled(policy.mode == 'unrestricted')
    notes = QCheckBox(t('assistant.include_personal_notes'))
    remote = QCheckBox(t('assistant.allow_remote_processing'))
    for c in (living, notes, remote):
        left.addWidget(c)
    providers = ai.config("providers")
    providerBox = options(
        [
            t('assistant.local' if ai.local(v["url"]) else 'assistant.remote')
            + " • "
            + v["name"]
            + " / "
            + v["model"]
            for v in providers
        ]
    )
    if not providers:
        providerBox.addItem(t('assistant.configure_ai_in_settings'))
    left.addWidget(providerBox)
    sources = [x for x in ai.config("sources", ai.defaults) if x["enabled"]]
    src = options([t("ai.personal") if x["name"]=="Personal research" else x["name"] for x in sources])

    def selected():
        r.require(src.currentIndex() >= 0, reference('message.enable_a_research_source'))
        return sources[src.currentIndex()]

    bar = row(right)
    src.setToolTip(
        t(
            'assistant.selected_website_only_no_search_has_been'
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
        terms.extend([question.text(), t("ai.rights") if selected().get("restrictions")== "Check item rights before copying or sharing" else selected().get("restrictions","")])
        confirm(
            d,
            'assistant.manual_search_nothing_sent',
            "\n".join(terms),
            "OK",
        )

    button(bar, 'assistant.prepare_search', lambda: run(d, search))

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
            selected=selected()["name"] if src.currentIndex()>=0 else "",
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
                goals[i]
                for i in range(len(goals))
                if objectives.item(i).checkState() == Qt.Checked
            ],
            question=question.text(),
        )
        from .discoveries import outcomes

        if confirm(
            d,
            'assistant.research_outcome',
            t(outcomes[status]),
            'assistant.save_for_review',
        ):
            r.review(p, p.marks.get("_discoveries", []) + [item])
            d.accept()

    def lookup():
        adapter = ai.OpenArchives(selected())
        query, ok = QInputDialog.getText(
            d,
            "Open Archives",
            t(
                'assistant.historical_name_only_no_living_people'
            ),
        )
        if not ok or not confirm(
            d,
            'assistant.external_search',
            "Open Archives • api.openarchieven.nl\n"
            + query
            + "\n"
            + t(
                'assistant.one_name_query_five_results_no_tree'
            ),
            'assistant.send_once',
        ):
            return
        r.require(chosen(who), reference('message.choose_a_person'))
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
            d, 'assistant.open_archives_index_leads'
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
            'assistant.replace_draft_with_this_lead',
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
        right, 'assistant.search_open_archives', lambda: run(d, lookup)
    )
    apiButton.hide()
    sourceFields = Fields(
        right,
        [
            ("name", 'assistant.record_title', ""),
            ("url", 'assistant.record_url', ""),
            ("repository", 'assistant.repository', ""),
            (
                "reference",
                'assistant.archive_id_register_page',
                "",
            ),
            ("class", 'assistant.evidence', r.classes),
        ],
        {},
    )
    from .discoveries import classes

    evidence_type = sourceFields.controls["class"]
    for i, c in enumerate(r.classes):
        evidence_type.setItemText(i, t(classes[c]))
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
            'assistant.paste_an_authorized_excerpt_or_transcription_here'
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
        from .local_files import local
        from .viewer import _raster
        img = _raster(local(path))
        r.require(not img.isNull(), reference('message.invalid_image'))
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
            t("assistant.evidence"),
            "",
            t("assistant.evidence")+" (*.txt *.md *.ged *.csv *.json *.png *.jpg *.jpeg *.tif *.tiff *.webp)",
        )[0]
        if path:
            from .viewer import text_file

            from .local_files import local
            file = local(path)
            r.require(file.stat().st_size < 20000000)
            sourceFields.controls["reference"].setText(file.name)
            if file.suffix.lower() in (".txt", ".md", ".ged", ".csv", ".json"):
                evidence.setPlainText(text_file(file))
            else:
                attach(file)

    if doc:
        personal = src.findText(t("ai.personal"))
        src.setCurrentIndex(personal)
        sourceFields.controls["name"].setText(doc.doc["title"])
        sourceFields.controls["url"].clear()
        sourceFields.controls["reference"].setText(doc.key)
        evidence.setPlainText(doc.trans.toPlainText())
        trace.update(method="project")
    bar = row(right)
    button(bar, 'assistant.load_evidence', lambda: run(d, load))
    if doc:
        from .archive import document_path

        try:
            path = document_path(p, doc.doc)
        except (OSError, ValueError):
            path = Path()
        if path.suffix.lower() in (".png", ".jpg", ".jpeg", ".tif", ".tiff", ".webp"):
            button(
                bar, 'assistant.attach_scan', lambda: run(d, lambda: attach(path))
            )
    button(
        bar,
        'assistant.remove_image',
        lambda: (attachment.clear(), image.clear()),
    )
    rights = QCheckBox(
        t(
            'assistant.i_may_store_this_excerpt_and_share'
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
            selected=selected()["name"] if src.currentIndex()>=0 else "",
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
                goals[i]
                for i in range(len(goals))
                if objectives.item(i).checkState() == Qt.Checked
            ],
            question=question.text(),
            context=r.context(
                p,
                target,
                depth.value() if depth.isEnabled() else scope.currentIndex(),
                living.isChecked() and policy.mode == 'unrestricted',
                notes.isChecked(),
                policy=privacy.Policy('historical' if policy.mode != 'strict' else 'strict', policy.age),
            ),
            evidence=e["text"],
            classification=e["class"],
        )
        objective_ids = data["objectives"]
        data["objectives"] = list(map(t,objective_ids))
        body = r.payload(cfg, data, attachment[0] if attachment else "")
        if not confirm(
            d,
            'assistant.transmission_preview',
            providerBox.currentText()
            + "\n"
            + cfg["url"]
            + "\n"
            + image.text()
            + "\n"
            + r.prompt
            + "\n"
            + json.dumps(data, ensure_ascii=False, indent=2),
            'assistant.send_once',
            'assistant.i_checked_all_private_content_including_attachments',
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
                objectives=objective_ids,
                model=cfg["model"],
                question=data["question"],
                raw=raw,
                submitted=data,
                operation=op,
                researchDate=str(date.today()),
            )
        if confirm(
            d,
            'assistant.unverified_suggestions',
            "\n\n".join(summary(x) for x in rows),
            'assistant.save_for_review',
        ):
            r.review(p, p.marks.get("_discoveries", []) + rows)
            d.accept()

    primary(b, 'assistant.preview_request', lambda: run(d, analyze))
    if d.exec():
        discover(w, doc)
    if before != p.head:
        w.refresh()


def discover(w, parent=None):
    p = w.p
    d, b = dialog(parent or w, 'assistant.research_discoveries')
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
        r.require(item["status"] != "Imported", reference('message.already_imported'))
        if status in ("Accepted", "Pending"):
            modal, box = dialog(d, 'assistant.evidence_comparison')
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
                            'assistant.value',
                            'assistant.date',
                            'assistant.place',
                            "",
                            'assistant.identity',
                            "Conflict",
                            'assistant.missing',
                            'assistant.interpretation',
                        ],
                    )
                    if k != "quote"
                ]
                + [
                    ("family", 'assistant.family', ""),
                    (
                        "slot",
                        'assistant.existing_person_s_role',
                        ["", "HUSB", "WIFE"],
                    ),
                    ("verification", 'assistant.corroboration_beyond_name', ""),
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
            slot.setItemText(1, t('assistant.father_partner'))
            slot.setItemText(2, t('assistant.mother_partner'))
            fields.read["slot"] = lambda: ["", "HUSB", "WIFE"][slot.currentIndex()]
            old = fields.controls["family"]
            family = QComboBox()
            family.addItem(t('assistant.new_family'), "")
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
            if kind in ("mother", "father"):
                from .graph import selectPerson
                from .forms import chosen

                form.addWidget(QLabel(t("review.who")))
                child = selectPerson(form, view.tree, item["target"])
                child.setObjectName("reviewChild")
                child.setEnabled(status == "Pending")
                parent = QComboBox()
                parent.setObjectName("reviewParent")
                parent.setPlaceholderText(t("forms.select_a_person"))
                layout.addRow(t("review.parent"), parent)

                def matches(value):
                    previous = parent.currentData() if parent.count() else item.get("parent_id")
                    parent.clear()
                    parent.addItem(t("review.new"), "")
                    for ident, label, birth in r.candidates(view.tree, value):
                        parent.addItem(f"{label} · {birth} · {ident}", ident)
                    # Require an explicit choice when a matching person exists.
                    parent.setCurrentIndex(parent.findData(previous) if previous
                                           else (0 if parent.count() == 1 else -1))

                matches(item["claim"]["value"])
                fields.controls["value"].textChanged.connect(matches)
                child.currentIndexChanged.connect(lambda: family.setEnabled(
                    child.currentData() == item["target"]))
            layout.setRowVisible(family, kind in r.kinds[1:6])
            layout.setRowVisible(slot, kind in ("child", "spouse"))
            fields.controls["verification"].setObjectName("verification")
            old.hide()
            for field in ("date", "place", "value", "identity"):
                fields.controls[field].setObjectName("review_" + field)
            fields.read["family"] = family.currentData
            accept = primary(box, 'assistant.confirm_review', modal.accept)
            if status == "Accepted":
                check = QCheckBox(
                    t(
                        'assistant.i_checked_identity_beyond_names_and_verified'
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
            r.validate(item["claim"], item["evidence"])
            if kind in ("mother", "father"):
                target_id = chosen(child)
                r.require(target_id, "forms.select_a_search_result_first")
                r.require(parent.currentIndex() >= 0, "review.wrong")
                if target_id != item["target"]:
                    item.setdefault("original_target", item["target"])
                    item.update(target=target_id, family="", verification="")
                item["parent_id"] = parent.currentData()
            item["anchor"] = r.person(Tree(p), item["target"]).val("NAME")
            if status == "Accepted":
                block = r.review_block(view.tree, view.families, item)
                r.require(
                    not block
                    and item["verification"].strip()
                    and (kind != "sibling" or item["family"])
                    and (kind not in ("spouse", "child") or item["slot"]),
                    block or "review.confirm",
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
            'assistant.controlled_import_preview',
            summary,
            'assistant.approve_import',
            'assistant.keep_both_after_reviewing_all_warnings_and'
            if plan[2]
            else 'assistant.i_verified_these_additions',
        ):
            from .api import reviewed_import
            reviewed_import(p, indices, plan)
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
            'assistant.delete_0_research_results_imported_facts_and'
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
        'assistant.open_source',
        lambda: run(
            d,
            lambda: ai.ManualSource(
                dict(enabled=True, url=record_url(current()["evidence"]))
            ).open(),
        ),
    )
    for key, label, status in [
        ("edit", 'assistant.edit_proposal', "Pending"),
        ("accept", 'assistant.accept', "Accepted"),
        ("reject", 'assistant.reject', "Rejected"),
    ]:
        buttons[key] = button(
            view.actions, label, lambda s=status: run(d, lambda: edit(s))
        )
    buttons["import"] = primary(
        view.actions, 'assistant.preview_imports', lambda: run(d, apply)
    )
    delete_labels = dict(
        selected='assistant.delete_selected',
        operation='assistant.delete_operation',
        rejected='assistant.delete_rejected',
        all='assistant.delete_all',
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

