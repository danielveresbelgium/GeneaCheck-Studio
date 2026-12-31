from html import escape as escape_tooltip
from .forms import *
from .archive import *
from .viewer import Viewer
from PySide6.QtGui import QColor
from PySide6.QtCore import QUrl
from .kinship import consolidate, repeats


def readable(tree, key):
    owner = tree.find(key.split("/")[0])
    if not owner:
        return t('library.unknown_entry')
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
                        "NAME": 'assistant.name',
                        "SEX": 'forms.sex',
                        "SOUR": 'library.citation_alt',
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
            yield r.id, t('discoveries.source') + " · " + name(tree, r)


def targets(p, tree, docs=True):
    yield from options(tree, True)
    if docs:
        for x, v in workspace(p.marks)["documents"].items():
            yield x, t("Document") + " · " + v["title"]
        for level, i, msg, detail, key in p.results:
            yield (
                "finding:" + key,
                t('library.finding')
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
    c.addItem(t('library.select'), "")
    for x, s in values:
        c.addItem(s, x)
    if key and c.findData(key) < 0:
        c.addItem(t('library.previous_link'), key)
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
        button(self.bar, 'assistant.cancel', self.reject)
        self.bar.addStretch()
        primary(self.bar, 'forms.save_changes', self.apply)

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
            w, 'library.edit_source' if x else 'library.new_source'
        )
        self.x = x
        r = self.tree.find(x)
        data = source_values(self.tree, r) if r else {}
        box = self.body
        g = section(box, t('library.identification'))
        self.inputs(g, {"TITL": source_fields["TITL"]}, data)
        self.typ = select(
            pairrow(g, t('library.source_type')),
            [(v.split("|")[0], t(v)) for v in types],
            data.get("_TYPE", ""),
        )
        self.inputs(
            g,
            {k: source_fields[k] for k in ("AUTH", "REPO", "PUBL", "_PUBDATE", "REFN")},
            data,
        )
        g = section(box, t('library.archive_and_access'))
        self.inputs(g, dict(list(source_fields.items())[6:]), data)
        label(
            box,
            t(
                'library.extra_fields_use_custom_tags_other_programs'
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
            'library.edit_citation'
            if existing
            else 'library.new_citation',
        )
        self.existing = existing
        self.x = x
        self.addr = addr
        g = section(
            self.body, t('library.connect_evidence_to_a_claim')
        )
        if existing:
            label(
                g, name(self.tree, self.tree.find(x)) + "\n" + readable(self.tree, addr)
            ).setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
            values = citation_values(location(self.tree, addr))
        else:
            self.source = select(
                pairrow(g, t('discoveries.source')),
                [(r.id, name(self.tree, r)) for r in self.tree.kind("SOUR")],
                x,
            )
            self.dest = select(
                pairrow(g, t('library.person_family_or_event')),
                options(self.tree),
                addr,
            )
            values = {}
        self.inputs(g, cite_fields, values)
        self.quality = select(
            pairrow(g, t('library.citation_quality')),
            list(
                zip(
                    "0123",
                    map(
                        t,
                        [
                            'library.unreliable',
                            'library.questionable',
                            'library.secondary_evidence',
                            'library.direct_evidence',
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
                'library.a_citation_records_where_information_came_from'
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
            'library.relocate_file'
            if relocate
            else 'library.document_details'
            if key
            else 'library.import_document',
        )
        self.key = key
        self.file = None
        self.item = item = workspace(self.p.marks)["documents"].get(key, {})
        g = section(self.body, t('library.file_location'))
        self.path = label(
            g,
            str(item.get("path", ""))
            if item
            else t(
                'library.choose_a_local_image_pdf_or_text'
            ),
        )
        self.relocating = relocate
        if not key or relocate:
            button(g, 'library.choose_file', self.pick)
        self.storage = combo(
            g,
            [
                'library.link_external_file',
                'library.copy_into_project_folder',
            ],
        )
        self.storage.setCurrentIndex(int(item.get("managed", False)))
        self.storage.setEnabled(not key or relocate)
        label(
            g,
            t(
                'library.a_link_needs_the_original_location_a'
            ),
        )
        self.same = label(g, "", "color:#b77523")
        self.inputs(
            self.body,
            {
                "title": 'library.document_title',
                "description": 'assistant.description',
                "type": 'library.document_type',
                "date": 'assistant.date',
            },
            item,
        )
        g = section(
            self.body,
            t(
                'library.associated_people_families_and_sources'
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
        button(g, 'library.add_link', self.addlink)
        self.inputs(
            self.body,
            {
                "transcript": 'library.transcription',
                "notes": 'library.research_notes',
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
            t("nav.documents")+" (" + " ".join("*" + x for x in sorted(extensions)) + ")",
        )[0]
        if file:
            self.setfile(file)

    def setfile(self, file):
        try:
            local_files.local(file)
        except local_files.UnsafePath as exc:
            self.msg.setText(t(str(exc)))
            return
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
            t('library.identical_file_already_linked')
            + join(same)
            if same
            else ""
        )

    def save(self):
        values = self.values()
        if self.relocating and not self.file:
            raise ValueError('library.choose_a_replacement_location')
        if not values["title"].strip():
            raise ValueError('library.enter_a_title')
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
            'library.research_task'
            if task
            else 'library.evidence_assessment',
        )
        self.category = category
        self.key = key
        d = workspace(self.p.marks)[category].get(key, {})
        g = section(
            self.body,
            t(
                'library.research_question'
                if task
                else 'library.assess_the_evidence_independently'
            ),
        )
        if d.get("_detached"):
            last = d["_detached"][-1]
            label(g, t("library.previous_link") + " · " + last["address"] + " · " + last["caption"])
        self.target = select(
            pairrow(g, t('library.linked_to')),
            targets(self.p, self.tree),
            d.get("target", target),
        )
        self.inputs(g, {"title": 'forms.title'}, d)
        self.status = combo(pairrow(g, "Status"), statuses if task else assessments)
        self.status.setCurrentIndex(d.get("status", 0))
        if task:
            self.priority = combo(
                pairrow(g, t('library.priority')),
                ['library.low', 'library.normal', 'library.high'],
            )
            self.priority.setCurrentIndex(d.get("priority", 1))
            self.inputs(
                g,
                {
                    "description": 'assistant.description',
                    "notes": 'library.research_notes',
                    "links": 'library.relevant_links',
                },
                d,
            )
            label(
                g,
                t('library.created')
                + " · "
                + d.get("created", today())
                + "      "
                + t('archive.completed')
                + " · "
                + (d.get("completed") or "—"),
            )
        else:
            self.inputs(
                g,
                {
                    "reason": 'library.reasoning',
                    "conflict": 'library.conflicting_information',
                    "date": 'library.verification_date',
                    "notes": 'library.researcher_notes',
                },
                d,
            )
        label(
            self.body,
            t(
                'library.saved_in_the_project_only_this_does'
            ),
        )

    def save(self):
        values = self.values()
        if not values["title"].strip():
            raise ValueError('library.enter_a_title')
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
                'library.search_titles_people_text_and_notes'
            )
        )
        bar.addWidget(self.search, 1)
        self.filter = combo(
            bar,
            ['library.all']
            + {
                "sources": types,
                "documents": [
                    'library.managed',
                    'library.external',
                    'assistant.missing',
                    "files.unchecked",
                ],
                "tasks": statuses,
                "evidence": assessments,
                "checks": severity,
            }[mode],
        )
        tools = row(box)
        if mode == "sources":
            primary(tools, 'library.new_source_alt', lambda: self.show(Source(w)))
            button(tools, 'library.edit_source', self.edit)
            button(
                tools,
                'library.citation',
                lambda: self.show(Cite(w, self.selected() or "")),
            )
            button(tools, 'library.delete_source', self.delete)
        elif mode == "documents":
            primary(
                tools,
                'library.import_document_alt',
                lambda: self.show(Document(w)),
            )
            button(tools, 'library.open_viewer', self.edit)
            button(
                tools,
                'library.edit_details',
                lambda: self.selected() and self.show(Document(w, self.selected())),
            )
            button(
                tools,
                'library.relocate_file',
                lambda: (
                    self.selected() and self.show(Document(w, self.selected(), True))
                ),
            )
        elif mode == "checks":
            label(
                tools,
                t(
                    'library.research_recommendations_are_separate_from_technical_errors'
                ),
            )
            button(tools, 'library.refresh', self.populate)
        else:
            primary(
                tools,
                'library.new_task'
                if mode == "tasks"
                else 'library.assess_evidence_alt',
                lambda: self.show(Research(w, mode)),
            )
            button(tools, 'library.edit', self.edit)
        tools.addStretch()
        for title, m in (
            [('nav.sources', "sources"), ('library.source_checks', "checks")]
            if mode in ("sources", "checks")
            else [('graph.tasks', "tasks"), ('assistant.evidence', "evidence")]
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
            heading(b, t('library.citation_manager'))
            b.addStretch()
            button(b, 'library.edit_citation', self.editcite)
            button(b, 'library.open_record', self.record)
            button(b, 'library.assess_evidence', self.assess)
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
                cell.setToolTip(escape_tooltip(str(v)))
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
                'archive.source_title',
                "Type",
                'assistant.repository',
                'discoveries.reference',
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
                'library.location',
                'library.transcription',
                'library.file',
            ]
            hashes = [v["sha"] for v in self.data[m].values()]
            for key, d in self.data[m].items():
                path = Path(str(d.get("path", "")))
                idx = document_status(self.p, d)
                add(
                    key,
                    [
                        d["title"],
                        d.get("type") or path.suffix,
                        self.filter.itemText(idx),
                        t('library.available') if d.get("transcript") else "—",
                        d.get("filename", path.name)
                        + (
                            t('library.identical')
                            if hashes.count(d["sha"]) > 1
                            else ""
                        ),
                    ],
                    idx,
                    d,
                )
        elif m == "checks":
            heads = ['library.level', 'library.check', "Record", "Detail"]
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
                'forms.title',
                "Status",
                'library.linked_to',
                'library.priority'
                if m == "tasks"
                else 'library.verification_date',
            ]
            for k, d in self.data[m].items():
                add(
                    k,
                    [
                        d["title"],
                        t((statuses if m == "tasks" else assessments)[d["status"]]),
                        (t("forms.unlinked_entry") if d.get("_detached") and not d.get("target")
                         else readable(self.tree, d["target"]) if d.get("_linkIds")
                         else d.get("caption")),
                        t(['library.low', 'library.normal', 'library.high'][d["priority"]])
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
            + t('library.double_click_to_open')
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
                'library.record_and_claim',
                'library.page',
                'library.entry',
                'archive.notes',
            ],
            self.cited,
        )
        if x:
            self.info.setText(
                f"{len(self.cited)} "
                + t('library.citations_for')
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
                    'library.remove_this_source_and_all_its_fields'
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
                        'library.cannot_display_file_check_its_location_or'
                    )
                    + " "
                    + t(str(exc))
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
