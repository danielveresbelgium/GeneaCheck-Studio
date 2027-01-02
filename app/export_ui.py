from .i18n import reference
from .forms import *
from .library import select
from .publish import *
from .graph import Canvas
from PySide6.QtGui import QPixmap, QImage
from PySide6.QtCore import QTimer
import pypdfium2 as pdfium


def boxChoice(layout, caption, values):
    b = pairrow(layout, t(caption))
    c = QComboBox()
    c.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    for k, v in values.items():
        c.addItem(t(v), k)
    b.addWidget(c, 1)
    return c


def checkbox(g, s, on=False):
    c = QCheckBox(t(s))
    c.setChecked(on)
    g.addWidget(c)
    return c


def selection_list(g, pairs):
    w = QListWidget()
    w.setMaximumHeight(180)
    for idx, desc in pairs:
        it = QListWidgetItem(desc, w)
        it.setData(Qt.UserRole, idx)
        it.setCheckState(Qt.Unchecked)
    g.addWidget(w)
    return w


def checked(w):
    return {
        w.item(i).data(Qt.UserRole)
        for i in range(w.count())
        if w.item(i).checkState() == Qt.Checked
    }


def valid_scopes(kind, visible, filtered):
    choices = {
        "person": ["person"],
        "family": ["family"],
        "data": ["all"],
        "ancestors": ["ancestors"],
        "descendants": ["descendants"],
        "chart": (["visible"] if visible else [])
        + ["combined", "ancestors", "descendants", "family"],
        "duplicates": ["all", "person", "selected"],
        "validation": ["all", "person", "family", "selected"],
    }.get(kind, ["all", "person", "family", "ancestors", "descendants", "selected"])
    if filtered and kind in ("validation", "duplicates", "workbook"):
        choices = ["filtered"] + choices
    return choices


class ExportDialog(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.w = parent
        self.p = parent.p
        self.tree = Tree(self.p)
        self.setWindowTitle(t('export_ui.export_reports'))
        self.resize(1210, 815)
        box = QVBoxLayout(self)
        box.setContentsMargins(21, 14, 21, 16)
        top = row(box)
        heading(top, self.windowTitle())
        top.addStretch()
        self.presets = combo(top, ['export_ui.presets'])
        self.presets.addItems(sorted(self.saved()))
        self.presets.activated.connect(self.restore)
        button(top, 'export_ui.save_preset', self.store)
        panes = row(box)
        left = QWidget()
        left.setMinimumWidth(440)
        left.setMaximumWidth(504)
        panes.addWidget(left)
        sidebar = QVBoxLayout(left)
        sidebar.setContentsMargins(0, 0, 10, 0)
        self.kind = boxChoice(
            sidebar, 'export_ui.report', {k: v[0] for k, v in kinds.items()}
        )
        self.fmt = boxChoice(sidebar, 'export_ui.file_format', {})
        self.scope = boxChoice(sidebar, 'export_ui.scope', {})
        self.tabs = QTabWidget()
        sidebar.addWidget(self.tabs, 1)

        def tab(s):
            w = QWidget()
            self.tabs.addTab(w, t(s))
            return scroll(QVBoxLayout(w))

        base = tab('export_ui.content')
        settings = tab('export_ui.layout')
        privacy = tab("Privacy")
        self.pairs = {}
        for tag in ("INDI", "FAM"):
            self.pairs[tag] = [
                (
                    r.i,
                    combine(
                        name(self.tree, r),
                        event(r, "BIRT" if tag == "INDI" else "MARR"),
                    ),
                )
                for r in ordered(self.tree, tag)
            ]
        self.target = select(base, [])
        self.records = selection_list(base, self.pairs["INDI"] + self.pairs["FAM"])
        self.gen = QSpinBox()
        self.gen.setRange(1, 100)
        self.gen.setValue(4)
        self.gen.setPrefix(t('export_ui.generations'))
        base.addWidget(self.gen)
        from . import i18n
        self.languages = ["en","nl"] + [k for k in i18n.catalogs if k not in ("en","nl")]
        self.languages = [k for k in self.languages if k in i18n.catalogs]
        self.lang = QComboBox()
        base.addWidget(self.lang)
        self.lang.addItems([i18n.catalogs[k]["_meta"]["name"] for k in self.languages])
        self.lang.setCurrentIndex(self.languages.index(i18n.current))
        self.title = QLineEdit()
        self.title.setPlaceholderText(
            t('export_ui.report_title_optional')
        )
        base.addWidget(self.title)
        self.author = QLineEdit()
        self.author.setPlaceholderText(t('export_ui.researcher_or_author'))
        base.addWidget(self.author)
        self.flags = {}
        for key, s, on in [
            ("citations", 'export_ui.source_citations', True),
            ("findings", 'export_ui.findings_and_alerts', True),
            ("photos", 'export_ui.photographs_from_local_media', False),
            ("documents", 'export_ui.historical_document_images', False),
            ("transcripts", 'export_ui.transcriptions', False),
        ]:
            self.flags[key] = checkbox(base, s, on)
        self.paper = combo(
            pairrow(settings, t('export_ui.paper')),
            ["A4", "A3", "A2", "A1", "A0", "Letter"],
        )
        self.margin = QSpinBox()
        self.margin.setRange(10, 40)
        self.margin.setValue(18)
        self.margin.setSuffix(" mm")
        pairrow(settings, t('export_ui.margins')).addWidget(self.margin)
        self.fontsize = QSpinBox()
        self.fontsize.setRange(9, 16)
        self.fontsize.setValue(11)
        self.fontsize.setSuffix(" pt")
        pairrow(settings, t('export_ui.font_size')).addWidget(self.fontsize)
        for key, s, on in [
            ("landscape", 'export_ui.landscape', False),
            ("cover", 'export_ui.cover_page', False),
            ("toc", 'export_ui.contents_for_long_reports', True),
            ("numbering", 'export_ui.page_numbers', True),
            ("marriages", 'export_ui.marriage_year_on_chart', True),
            ("dark", 'export_ui.dark_chart_background', False),
            ("tiled", 'export_ui.tile_chart_across_pdf_pages', False),
        ]:
            self.flags[key] = checkbox(settings, s, on)
        self.scale = QSpinBox()
        self.scale.setRange(1, 6)
        self.scale.setValue(3)
        pairrow(settings, "PNG ×").addWidget(self.scale)
        self.living = boxChoice(
            privacy,
            'export_ui.living_or_uncertain',
            {
                "mask": 'export_ui.replace_with_private',
                "exclude": 'export_ui.exclude',
                "include": 'export_ui.include_names',
            },
        )
        for key, s, on in [
            ("years", 'export_ui.show_birth_years_only', True),
            (
                "notes",
                'export_ui.include_notes_and_research_text',
                False,
            ),
            (
                "contacts",
                'export_ui.allow_contact_details_in_text',
                False,
            ),
            (
                "private",
                'export_ui.include_restricted_data_and_all_files',
                False,
            ),
        ]:
            self.flags[key] = checkbox(privacy, s, on)
        label(
            privacy,
            t(
                'export_ui.free_text_and_media_require_names_full'
            ),
        )
        button(
            privacy,
            'export_ui.review_potentially_living_people',
            self.review,
        )
        label(
            privacy,
            t('export_ui.documents_approved_individually'),
        )
        button(
            privacy,
            'export_ui.enable_full_research_text',
            self.fullText,
        )
        self.allowed = selection_list(
            privacy,
            [(k, d.get("title", "")) for k, d in self.p.research["documents"].items()],
        )
        self.visible = (
            parent.graph.visible_layout
            if parent.page == 8 and hasattr(parent.graph, "visible_layout")
            else None
        )
        self.filtered = (
            [key[0] for key, vals in parent.rows if not key[1]]
            if parent.page in (3, 4)
            else None
        )
        self.archived = (
            [key for key, vals in parent.rows if key[1]]
            if parent.page in (3, 4)
            else []
        )
        self.current = -1
        if parent.page in (1, 2) and parent.table.currentRow() >= 0:
            self.current = parent.rows[parent.table.currentRow()][0]
        if self.visible:
            self.current = parent.graph.root
        right = QVBoxLayout()
        panes.addLayout(right, 1)
        controls = row(right)
        heading(controls, t('export_ui.report_preview'))
        controls.addStretch()
        self.back = button(controls, "‹", lambda: self.showpage(-1))
        self.counter = label(controls, "")
        self.forward = button(controls, "›", lambda: self.showpage(1))
        self.stack = QStackedWidget()
        right.addWidget(self.stack, 1)
        self.msg = QPlainTextEdit()
        self.msg.setReadOnly(True)
        self.stack.addWidget(self.msg)
        self.canvas = Canvas()
        self.scene = QGraphicsScene(self.canvas)
        self.canvas.setScene(self.scene)
        self.canvas.setDragMode(QGraphicsView.ScrollHandDrag)
        self.stack.addWidget(self.canvas)
        self.summary = label(right, "")
        self.risk = label(box, "", "color:#b56622;font-weight:600")
        bar = row(box)
        button(bar, 'assistant.cancel', self.reject)
        bar.addStretch()
        button(bar, 'export_ui.refresh_preview', self.preview)
        self.writeButton = primary(
            bar, 'export_ui.export_to_new_file', self.write
        )
        self.kind.currentIndexChanged.connect(self.configure)
        self.scope.currentIndexChanged.connect(self.scopeChanged)
        for v in left.findChildren(QComboBox):
            v.currentTextChanged.connect(self.invalidate)
        for v in left.findChildren(QLineEdit):
            v.textChanged.connect(self.invalidate)
        for v in left.findChildren(QSpinBox):
            v.valueChanged.connect(self.invalidate)
        for v in left.findChildren(QCheckBox):
            v.toggled.connect(self.invalidate)
        for v in [self.records, self.allowed]:
            v.itemChanged.connect(self.invalidate)
        default = {
            1: "person",
            2: "family",
            3: "validation",
            4: "duplicates",
            5: "sources",
            8: "chart",
            9: "documents",
            10: "research",
        }.get(parent.page, "history")
        self.kind.setCurrentIndex(self.kind.findData(default))
        self.configure()
        self.invalidate()

    def fullText(self):
        if (
            QMessageBox.question(
                self,
                "GeneaCheck",
                t(
                    'export_ui.allow_names_birth_dates_notes_and_contact'
                ),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            == QMessageBox.Yes
        ):
            self.living.setCurrentIndex(2)
            self.flags["years"].setChecked(False)
            self.flags["notes"].setChecked(True)
            self.flags["contacts"].setChecked(True)

    def saved(self):
        return json.loads(self.w.cfg.value("export_presets", "{}"))

    def store(self):
        title, ok = QInputDialog.getText(
            self, "GeneaCheck", t('export_ui.preset_name')
        )
        if ok and title.strip():
            prefs = self.saved()
            prefs[title] = [
                self.kind.currentData(),
                self.fmt.currentText(),
                self.scope.currentData(),
                self.lang.currentIndex(),
                self.paper.currentIndex(),
                self.margin.value(),
                self.fontsize.value(),
                self.gen.value(),
                self.scale.value(),
                {
                    k: v.isChecked()
                    for k, v in self.flags.items()
                    if k not in ("private", "contacts", "notes", "years")
                },
            ]
            self.w.cfg.setValue("export_presets", json.dumps(prefs))
            if self.presets.findText(title) < 0:
                self.presets.addItem(title)

    def restore(self, j):
        if not j:
            return
        k, f, s, l, p, m, size, g, z, flags = self.saved()[self.presets.currentText()]
        self.kind.setCurrentIndex(self.kind.findData(k))
        self.fmt.setCurrentText(f)
        self.scope.setCurrentIndex(max(0, self.scope.findData(s)))
        self.lang.setCurrentIndex(l)
        self.paper.setCurrentIndex(p)
        self.margin.setValue(m)
        self.fontsize.setValue(size)
        self.gen.setValue(g)
        self.scale.setValue(z)
        for key, v in flags.items():
            self.flags[key].setChecked(v)
        self.invalidate()

    def review(self):
        d = QDialog(self)
        d.resize(540, 570)
        box = QVBoxLayout(d)
        label(
            box,
            t(
                'export_ui.no_clear_evidence_of_death_or_a'
            ),
        )
        a = QListWidget()
        box.addWidget(a)
        for i, s in self.pairs["INDI"]:
            n = self.tree.roots[i]
            if uncertain(n) or protected(n):
                a.addItem(s)
        button(box, 'assistant.close', d.accept)
        d.exec()

    def configure(self, *_):
        k = self.kind.currentData()
        self.fmt.clear()
        self.fmt.addItems(kinds[k][1].upper().split())
        self.scope.clear()
        for s in valid_scopes(k, self.visible, self.filtered is not None):
            self.scope.addItem(t(scopes[s]), s)
        self.scopeChanged()
        for key in ("photos", "documents", "transcripts", "citations"):
            self.flags[key].setVisible(
                k not in ("chart", "validation", "duplicates", "data")
            )
        for key in ("marriages", "dark", "tiled"):
            self.flags[key].setVisible(k == "chart")
        for key in ("cover", "toc"):
            self.flags[key].setVisible(k != "chart")
        self.tabs.setEnabled(k != "data")
        self.flags["citations"].setChecked(True)
        self.flags["findings"].setChecked(True)
        self.flags["citations"].setEnabled(k != "sources")
        self.flags["findings"].setEnabled(k not in ("validation", "duplicates"))

    def scopeChanged(self, *_):
        s = self.scope.currentData()
        self.target.clear()
        self.target.setVisible(
            s in ("person", "family", "ancestors", "descendants", "combined")
        )
        self.gen.setVisible(s in ("ancestors", "descendants", "combined"))
        self.records.setVisible(s == "selected")
        if s in ("person", "family", "ancestors", "descendants", "combined"):
            for i, text in self.pairs["FAM" if s == "family" else "INDI"]:
                self.target.addItem(text, i)
            self.target.setCurrentIndex(max(0, self.target.findData(self.current)))

    def invalidate(self, *_):
        if getattr(self, "doc", None) is not None:
            self.doc.close()
            self.doc = None
        self.data = None
        self.ready = False
        self.writeButton.setEnabled(False)
        self.counter.clear()
        self.stack.setCurrentIndex(0)
        k = self.kind.currentData()
        direct = k == "data" and self.fmt.currentText() == "GED"
        self.tabs.setHidden(direct)
        if direct:
            self.writeButton.setEnabled(True)
            self.msg.setPlainText(t("ged.direct"))
            self.summary.setText(t("ged.warning"))
            self.risk.setText(t("ged.info"))
            return
        self.msg.setPlainText(
            t(
                'export_ui.choose_content_layout_and_privacy_settings_select'
            )
        )
        self.summary.setText(
            t(
                'export_ui.raw_data_includes_all_original_details_including'
            )
            if k == "data"
            else t(
                'export_ui.review_the_privacy_tab_people_without_clear'
            )
        )
        self.risk.setText(
            t(
                'export_ui.exports_omit_revision_history_and_project_only'
            )
        )

    def options(self):
        root = chosen(self.target) if self.target.count() else self.current
        o = Options(
            kind=self.kind.currentData(),
            scope=self.scope.currentData(),
            nl=self.languages[self.lang.currentIndex()],
            title=self.title.text(),
            author=self.author.text(),
            generations=self.gen.value(),
            root=root if root is not None else -1,
            selected=checked(self.records),
            filtered=self.filtered,
            archived=self.archived,
            visible=self.visible,
            paper=self.paper.currentText(),
            margin=self.margin.value(),
            font=self.fontsize.value(),
            scale=self.scale.value(),
            public_docs=checked(self.allowed),
            living=self.living.currentData(),
            **{k: c.isChecked() for k, c in self.flags.items()},
        )
        if o.scope == "selected" and not o.selected:
            raise ValueError(t('export_ui.select_records_first'))
        return o

    def preview(self):
        self.invalidate()
        try:
            self.format = self.fmt.currentText().lower()
            o = self.options()
            self.o = o
            if o.kind == "data":
                self.msg.setPlainText(
                    t(
                        'export_ui.unfiltered_export_of_all_records_the_gedcom'
                    )
                    + "\n\n"
                    + str(len(self.p.rs))
                    + t('export_ui.records')
                    + "\n"
                    + "\n".join(
                        f"{t(s)}   {sum(v[0] == j for v in self.p.results)}"
                        for j, s in enumerate(severity)
                    )
                    + "\n\n"
                    + "\n".join(t(r[2]) for r in self.p.results if r[0] < 2)
                )
            else:
                pub = Publication(self.p, o)
                if self.format == "xlsx" and len(self.p.rs) >= 1000:
                    from .gui_task import calculate
                    from concurrent.futures import CancelledError
                    try:
                        self.data = calculate(self, lambda: generate(pub, "xlsx"), "task.list")
                    except CancelledError:
                        self.invalidate()
                        self.msg.setPlainText(t("message.cancelled"))
                        self.stack.setCurrentIndex(0)
                        return
                else:
                    self.data = generate(pub, self.format)
                self.summary.setText(
                    pub.summary()
                    + "\n"
                    + t('export_ui.living_or_uncertain')
                    + f"   {len(pub.uncertain)}   ·   "
                    + self.living.currentText()
                    + "   ·   "
                    + t('archive.notes')
                    + " "
                    + ("✓" if pub.allow_notes else "—")
                    + "   ·   "
                    + t('export_ui.contacts_allowed')
                    + " "
                    + ("✓" if o.contacts else "—")
                )
                if self.format == "pdf":
                    self.doc = pdfium.PdfDocument(self.data)
                    self.index = 0
                    self.showpage(0)
                elif self.format in ("svg", "png"):
                    pix = QPixmap()
                    pix.loadFromData(self.data)
                    self.display(pix)
                else:
                    if o.kind == "workbook":
                        parts = [
                            f"{s}   ({len(rows)})\n"
                            + "   /   ".join(head)
                            + "\n"
                            + "\n".join("   ".join(r) for r in rows[:3])
                            for s, head, rows in (
                                sheets(pub)[7:9]
                                if o.scope == "filtered"
                                else sheets(pub)
                            )
                        ]
                    elif o.kind == "website":
                        parts = [
                            v["name"] + "   " + v["birth"] for v in pub.people.values()
                        ] + [v["name"] for v in pub.families.values()]
                    else:
                        parts = [
                            name + "\n" + "\n".join(a + "   " + b for a, b in rows)
                            for _, name, rows, images in sections(pub)
                        ]
                    self.msg.setPlainText(
                        t('export_ui.content_preview')
                        + "\n\n"
                        + pub.title
                        + "\n\n"
                        + "\n\n".join(parts[:100])
                    )
                self.risk.setText(
                    join(
                        dict.fromkeys(
                            pub.warning
                            + [
                                t(
                                    'export_ui.reports_omit_raw_tags_project_history_and'
                                )
                            ]
                        )
                    )
                )
            self.ready = True
            self.writeButton.setEnabled(True)
        except Exception as exc:
            self.msg.setPlainText(t(str(exc)))
            self.stack.setCurrentIndex(0)

    def display(self, pix):
        if pix.isNull():
            raise ValueError(reference('message.preview_unavailable'))
        self.stack.setCurrentIndex(1)
        self.scene.clear()
        self.scene.addPixmap(pix)
        self.scene.setSceneRect(self.scene.itemsBoundingRect())
        QTimer.singleShot(0, self.canvas, self.canvas.fit)

    def showpage(self, delta):
        if not getattr(self, "doc", None) or self.format != "pdf":
            return
        self.index = max(0, min(self.index + delta, len(self.doc) - 1))
        pg = self.doc[self.index]
        bm = pg.render(scale=min(1.7, 2100 / max(pg.get_size())), rev_byteorder=True)
        im = QImage(
            bytes(bm.buffer), bm.width, bm.height, bm.stride, QImage.Format_RGB888
        ).copy()
        bm.close()
        pg.close()
        self.display(QPixmap.fromImage(im))
        self.counter.setText(f"{self.index + 1} / {len(self.doc)}")

    def write(self):
        from concurrent.futures import CancelledError
        from .gui_task import calculate
        direct = self.kind.currentData() == "data" and self.fmt.currentText() == "GED"
        if direct:
            self.o = self.options()
            self.format = "ged"
            revision = self.p.head
        elif not self.ready:
            return
        if (
            self.o.kind == "data"
            or self.o.living == "include"
            or self.o.private
            or self.o.contacts
        ):
            if (
                QMessageBox.question(
                    self,
                    "GeneaCheck",
                    t('ged.warning') if direct else t(
                        'export_ui.this_file_may_contain_private_information_create'
                    ),
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No,
                )
                != QMessageBox.Yes
            ):
                return
        ext = "." + self.format
        path = QFileDialog.getSaveFileName(
            parent=self,
            caption=self.windowTitle(),
            dir="GeneaCheck-" + self.o.kind + ext,
            filter="*" + ext,
            options=QFileDialog.Option.DontConfirmOverwrite,
        )[0]
        if path:
            if not path.lower().endswith(ext):
                path += ext
            try:
                if direct:
                    if self.w.p is not self.p or self.p.head != revision:
                        raise CancelledError()
                    self.p.export(path, calculate=lambda job: calculate(self, job, "ged.write"))
                else:
                    save(self.p, path, self.format, self.data, self.o.nl)
            except CancelledError:
                self.msg.setPlainText(t("message.cancelled"))
                return
            except FileExistsError:
                QMessageBox.warning(self, "GeneaCheck", t(
                    'export_ui.file_already_exists_choose_a_new_export'
                ))
                return
            except Exception as exc:
                QMessageBox.warning(self, "GeneaCheck", t(
                    'export_ui.export_failed_check_the_destination_and_file'
                ) + " " + t(str(exc)))
                return
            QMessageBox.information(
                self,
                "GeneaCheck",
                t('export_ui.local_export_verified'),
            )
            self.accept()
