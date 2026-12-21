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
        self.setWindowTitle(t("Export & Reports|Export en rapporten"))
        self.resize(1210, 815)
        box = QVBoxLayout(self)
        box.setContentsMargins(21, 14, 21, 16)
        top = row(box)
        heading(top, self.windowTitle())
        top.addStretch()
        self.presets = combo(top, ["Presets|Voorinstellingen"])
        self.presets.addItems(sorted(self.saved()))
        self.presets.activated.connect(self.restore)
        button(top, "Save preset|Instellingen bewaren", self.store)
        panes = row(box)
        left = QWidget()
        left.setMinimumWidth(440)
        left.setMaximumWidth(504)
        panes.addWidget(left)
        sidebar = QVBoxLayout(left)
        sidebar.setContentsMargins(0, 0, 10, 0)
        self.kind = boxChoice(
            sidebar, "Report|Rapport", {k: v[0] for k, v in kinds.items()}
        )
        self.fmt = boxChoice(sidebar, "File format|Bestandsindeling", {})
        self.scope = boxChoice(sidebar, "Scope|Bereik", {})
        self.tabs = QTabWidget()
        sidebar.addWidget(self.tabs, 1)

        def tab(s):
            w = QWidget()
            self.tabs.addTab(w, t(s))
            return scroll(QVBoxLayout(w))

        base = tab("Content|Inhoud")
        settings = tab("Layout|Opmaak")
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
        self.gen.setPrefix(t("Generations   |Generaties   "))
        base.addWidget(self.gen)
        self.lang = combo(base, ["English", "Nederlands"])
        self.lang.setCurrentIndex(int(widgets.nl))
        self.title = QLineEdit()
        self.title.setPlaceholderText(
            t("Report title (optional)|Rapporttitel (optioneel)")
        )
        base.addWidget(self.title)
        self.author = QLineEdit()
        self.author.setPlaceholderText(t("Researcher or author|Onderzoeker of auteur"))
        base.addWidget(self.author)
        self.flags = {}
        for key, s, on in [
            ("citations", "Source citations|Bronvermeldingen", True),
            ("findings", "Findings and alerts|Bevindingen en meldingen", True),
            ("photos", "Photographs from local media|Foto’s uit lokale media", False),
            ("documents", "Historical document images|Historische documenten", False),
            ("transcripts", "Transcriptions|Transcripties", False),
        ]:
            self.flags[key] = checkbox(base, s, on)
        self.paper = combo(
            pairrow(settings, t("Paper|Papier")),
            ["A4", "A3", "A2", "A1", "A0", "Letter"],
        )
        self.margin = QSpinBox()
        self.margin.setRange(10, 40)
        self.margin.setValue(18)
        self.margin.setSuffix(" mm")
        pairrow(settings, t("Margins|Marges")).addWidget(self.margin)
        self.fontsize = QSpinBox()
        self.fontsize.setRange(9, 16)
        self.fontsize.setValue(11)
        self.fontsize.setSuffix(" pt")
        pairrow(settings, t("Font size|Lettergrootte")).addWidget(self.fontsize)
        for key, s, on in [
            ("landscape", "Landscape|Liggend", False),
            ("cover", "Cover page|Voorblad", False),
            ("toc", "Contents for long reports|Inhoud voor lange rapporten", True),
            ("numbering", "Page numbers|Paginanummers", True),
            ("marriages", "Marriage year on chart|Huwelijksjaar op diagram", True),
            ("dark", "Dark chart background|Donkere achtergrond", False),
            ("tiled", "Tile chart across PDF pages|Verdeel over PDF-pagina’s", False),
        ]:
            self.flags[key] = checkbox(settings, s, on)
        self.scale = QSpinBox()
        self.scale.setRange(1, 6)
        self.scale.setValue(3)
        pairrow(settings, "PNG ×").addWidget(self.scale)
        self.living = boxChoice(
            privacy,
            "Living or uncertain|Levend of onzeker",
            {
                "mask": "Replace with Private|Afschermen",
                "exclude": "Exclude|Uitsluiten",
                "include": "Include names|Namen opnemen",
            },
        )
        for key, s, on in [
            ("years", "Show birth years only|Alleen geboortejaren", True),
            (
                "notes",
                "Include notes and research text|Notities en onderzoek opnemen",
                False,
            ),
            (
                "contacts",
                "Allow contact details in text|Contactgegevens toestaan",
                False,
            ),
            (
                "private",
                "Include restricted data and all files|Privégegevens en alle bestanden opnemen",
                False,
            ),
        ]:
            self.flags[key] = checkbox(privacy, s, on)
        label(
            privacy,
            t(
                "Free text and media require names, full dates, notes and contact permission. Review every file before sharing.|Vrije tekst en media vereisen namen, volledige datums, notities en contacttoestemming. Controleer elk bestand."
            ),
        )
        button(
            privacy,
            "Review potentially living people|Mogelijk levende personen bekijken",
            self.review,
        )
        label(
            privacy,
            t("Documents approved individually|Afzonderlijk goedgekeurde documenten"),
        )
        button(
            privacy,
            "Enable full research text…|Alle onderzoekstekst toestaan…",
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
        heading(controls, t("Report preview|Voorbeeld"))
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
        button(bar, "Cancel|Annuleren", self.reject)
        bar.addStretch()
        button(bar, "Refresh preview|Voorbeeld vernieuwen", self.preview)
        self.writeButton = primary(
            bar, "Export to new file|Nieuw bestand maken", self.write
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
                    "Allow names, birth dates, notes and contact details? Restricted records and documents still need separate approval.|Namen, geboortedatums, notities en contactgegevens toestaan? Privégegevens en documenten vereisen aparte toestemming."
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
            self, "GeneaCheck", t("Preset name|Naam instelling")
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
                "No clear evidence of death, or a restricted record. Check these people before allowing names.|Geen duidelijk bewijs van overlijden of afgeschermd. Controleer deze personen."
            ),
        )
        a = QListWidget()
        box.addWidget(a)
        for i, s in self.pairs["INDI"]:
            n = self.tree.roots[i]
            if uncertain(n) or protected(n):
                a.addItem(s)
        button(box, "Close|Sluiten", d.accept)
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
        self.msg.setPlainText(
            t(
                "Choose content, layout and privacy settings. Select Refresh preview before exporting.|Kies inhoud, opmaak en privacy. Kies Voorbeeld vernieuwen voor export."
            )
        )
        self.summary.setText(
            t(
                "Raw data includes all original details, including living people. No privacy filters apply.|Volledige gegevens inclusief levende personen. Geen privacyfilters."
            )
            if k == "data"
            else t(
                "Review the Privacy tab. People without clear evidence of death are protected by default.|Controleer Privacy. Personen zonder duidelijk bewijs van overlijden zijn standaard afgeschermd."
            )
        )
        self.risk.setText(
            t(
                "Exports omit revision history and project-only metadata. Keep the project and document folder.|Export mist geschiedenis en projectspecifieke gegevens. Bewaar project en documentenmap."
            )
        )

    def options(self):
        root = chosen(self.target) if self.target.count() else self.current
        o = Options(
            kind=self.kind.currentData(),
            scope=self.scope.currentData(),
            nl=bool(self.lang.currentIndex()),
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
            raise ValueError(t("Select records first.|Kies eerst vermeldingen."))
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
                        "Unfiltered export of all records. The GEDCOM version stays unchanged. JSON includes record text, findings and rules. Neither contains the project history or document files.|Ongefilterde export van alle vermeldingen. De GEDCOM-versie blijft gelijk. JSON bevat ook controles en regels. Geen projectgeschiedenis of bestanden."
                    )
                    + "\n\n"
                    + str(len(self.p.rs))
                    + t(" records| vermeldingen")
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
                self.data = generate(pub, self.format)
                self.summary.setText(
                    pub.summary()
                    + "\n"
                    + t("Living or uncertain|Levend of onzeker")
                    + f"   {len(pub.uncertain)}   ·   "
                    + self.living.currentText()
                    + "   ·   "
                    + t("Notes|Notities")
                    + " "
                    + ("✓" if pub.allow_notes else "—")
                    + "   ·   "
                    + t("Contacts allowed|Contact toegestaan")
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
                        t("Content preview|Inhoudsvoorbeeld")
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
                                    "Reports omit raw tags, project history and original media files. Review before sharing.|Rapporten missen ruwe tags, geschiedenis en originele mediabestanden. Controleer voor delen."
                                )
                            ]
                        )
                    )
                )
            self.ready = True
            self.writeButton.setEnabled(True)
        except Exception as exc:
            self.msg.setPlainText(str(exc))
            self.stack.setCurrentIndex(0)

    def display(self, pix):
        if pix.isNull():
            raise ValueError("Preview unavailable")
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
        if not self.ready:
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
                    t(
                        "This file may contain private information. Create the local export?|Dit bestand kan privégegevens bevatten. Lokaal exporteren?"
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
                save(self.p, path, self.format, self.data, int(self.o.nl))
            except FileExistsError:
                QMessageBox.warning(self, "GeneaCheck", t(
                    "File already exists. Choose a new export name.|Bestand bestaat al. Kies een nieuwe naam."
                ))
                return
            except Exception as exc:
                QMessageBox.warning(self, "GeneaCheck", t(
                    "Export failed. Check the destination and file name.|Export mislukt. Controleer de map en bestandsnaam."
                ) + " " + str(exc))
                return
            QMessageBox.information(
                self,
                "GeneaCheck",
                t("Local export verified.|Lokale export gecontroleerd."),
            )
            self.accept()
