from html import escape as escape_tooltip
from .forms import *
from . import widgets
from PySide6.QtGui import QFont, QIcon, QPixmap, QPainter
from PySide6.QtCore import QStandardPaths, QSize
import sys, datetime

from .graph import Graph, Creation
from .wizard import configure, history, evidence

from .library import Library

from .ordering import fold, ordered, key as record_key

from . import assistant
from . import VERSION, management, i18n
from PySide6.QtCore import QTimer
pages.extend(['nav.documents', 'nav.research'])
pages.extend(['nav.ai_research','nav.discoveries'])
steps = [
    'ui.open_your_family_tree',
    'ui.run_genealogy_checks',
    'ui.review_the_findings',
    'ui.correct_the_information_or_record_your_decision',
    'ui.export_your_updated_family_tree',
]
openTree = 'ui.open_a_gedcom_file'
openExisting = 'ui.open_an_existing_project'
example = 'ui.try_an_example_project'


def history_label(desc):
    if desc == "Delete family branch":
        return t("branch.title")
    prefix,sep,subject = desc.partition(" · ")
    if prefix in ("Source","Citation","Remove source","Merge","Document","Research review","Import",
                  "Reviewed evidence import","Delete research results","New Project"):
        return t(prefix)+sep+subject
    return desc


def icon(code):
    p = QPixmap(44, 44)
    p.fill(Qt.transparent)
    a = QPainter(p)
    a.setPen(QColor("white"))
    f = QFont("Segoe MDL2 Assets")
    f.setPixelSize(34)
    a.setFont(f)
    a.drawText(p.rect(), Qt.AlignCenter, chr(code))
    a.end()
    return QIcon(p)


from .export_ui import ExportDialog


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.cfg = QSettings("GeneaCheck", "Studio")
        from .privacy import initialize
        initialize(self.cfg)
        widgets.nl = i18n.select(self.cfg.value("language020","en"))
        self.clock = QTimer(self)
        self.clock.timeout.connect(lambda:management.scheduled(self))
        self.clock.start(60000)
        self.dark = self.cfg.value("dark", "0") == "1"
        self.resize(1300, 810)
        self.p = None
        self.setWindowTitle("GeneaCheck Studio  " + VERSION)
        self.build()

    def build(self, page=0):
        self.setStyleSheet(
            """
        QGroupBox{font-weight:600;border:1px solid EDGE;border-radius:8px;margin-top:12px;padding:14px 6px 6px} QGroupBox::title{subcontrol-origin:margin;left:12px;padding:0 6px} QTableWidget::item{padding:6px;border-bottom:1px solid EDGE} QWidget{font:10pt "Segoe UI";color:INK;background:BG}
        QPushButton,QComboBox,QSpinBox,QLineEdit{background:PANEL;border:1px solid EDGE;border-radius:6px;padding:7px}
        QPushButton:hover{border-color:#1aaa96}
        QPushButton#main{background:#087868;color:white;font-weight:bold}
        QListWidget{background:#122c3b;color:white;border:0;border-radius:9px;padding:8px}
        QListWidget::item{padding:14px}
        QListWidget::item:selected{background:#087868;border-radius:6px}
        QHeaderView::section{background:BG;padding:8px;border:0;font-weight:bold}
        QTableWidget,QTreeWidget{background:PANEL;border:1px solid EDGE;selection-background-color:#087868;selection-color:white}
        QLabel#card{background:PANEL;border:1px solid EDGE;border-radius:9px;padding:20px;font-size:15pt}
        """.replace("INK", "#e7eff4" if self.dark else "#183448")
            .replace("BG", "#14232f" if self.dark else "#f1f5f7")
            .replace("PANEL", "#203442" if self.dark else "white")
            .replace("EDGE", "#425964" if self.dark else "#d5e0e6")
        )

        self.menuBar().clear()
        self.fileMenu = file = self.menuBar().addMenu(t('library.file'))
        file.addAction(t('project.new'),self.newProject).setShortcut("Ctrl+N")
        if self.p:
            from . import integrity_ui
            file.addAction(t("integrity.title"), lambda: integrity_ui.run(self))
            research = self.menuBar().addMenu(t('nav.ai_research'))
            research.addAction(t('ui.research_selection'),lambda: assistant.run(self,lambda:assistant.launch(self,assistant.selected_person(self))))
            research.addAction(t(pages[12]),lambda:assistant.discover(self))
        help = self.menuBar().addMenu(t('ui.help'))
        help.addAction(t('ui.user_guide'), self.help)
        from . import update_ui
        update_ui.menu(self, help)
        help.addAction(
            t('forms.advanced_gedcom_editor'), self.advanced
        ).setEnabled(bool(self.p))
        w = QWidget()
        self.setCentralWidget(w)
        layout = QVBoxLayout(w)
        layout.setContentsMargins(19, 10, 19, 18)
        layout.setSpacing(14)
        bar = row(layout)
        bar.addWidget(
            QLabel('<h2>GeneaCheck <span style="color:#17a48e">Studio</span></h2>')
        )
        bar.addStretch()
        button(bar,'project.new',self.newProject)
        button(bar, 'ui.open_gedcom', self.importFile).setToolTip(
            t(openTree)
        )
        button(bar, 'ui.open_project', self.openFile).setToolTip(
            t(openExisting)
        )
        if self.p:
            primary(bar, 'ui.run_checks', self.run)
            button(
                bar,
                'ui.export_reports',
                lambda: ExportDialog(self).exec(),
            )
            project = row(layout)
            self.saveButton = button(
                project, 'project.save', self.saveProject
            )
            self.saveAsButton = button(
                project, 'ui.save_project_as', self.saveProjectAs
            )
            button(project, 'ui.undo', lambda: self.step(-1))
            button(project, 'ui.redo', lambda: self.step(1))
            for control, shortcut in [
                (self.saveButton, "Ctrl+S"),
                (self.saveAsButton, "Ctrl+Shift+S"),
            ]:
                control.setShortcut(shortcut)
                control.setToolTip(shortcut)
            location = str(self.p.path.absolute())
            self.location = QLabel(
                t('ui.auto_save_on')
                + " · "
                + self.p.path.name
                + " · "
                + location
            )
            self.location.setTextFormat(Qt.PlainText)
            self.location.setTextInteractionFlags(Qt.TextSelectableByMouse)
            self.location.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            self.location.setToolTip(escape_tooltip(location))
            project.addWidget(self.location, 1)
            self.setWindowTitle(f"{self.p.path.name} — GeneaCheck Studio {VERSION}")
        main = row(layout)
        main.setSpacing(20)
        sidebar = QWidget()
        sidebar.setFixedWidth(204)
        side = QVBoxLayout(sidebar)
        side.setContentsMargins(0, 0, 0, 0)
        side.setSpacing(10)
        main.addWidget(sidebar)
        self.nav = QListWidget()
        self.nav.setStyleSheet("QListWidget::item{padding:9px}")
        side.addWidget(self.nav, 1)
        self.nav.setFixedWidth(204)
        self.nav.setIconSize(QSize(19, 19))
        self.nav.setSpacing(2)
        for j, code in enumerate(
            [
                0xE80F,
                0xE77B,
                0xE716,
                0xE9D5,
                0xE8C8,
                0xE8A5,
                0xE81C,
                0xE713,
                0xE8D4,
                0xE8B7,
                0xE9D9,
                0xE721,
                0xE8F1,
            ]
        ):
            it = QListWidgetItem(icon(code), "  " + t(pages[j]), self.nav)
            if not self.p and j not in (0, 7):
                it.setFlags(Qt.NoItemFlags)
                it.setToolTip(t('ui.open_a_tree_to_begin'))
        # Preserve stable page numbers for shortcuts, history and graph actions.
        self.nav.item(7).setHidden(True)
        self.settingsButton = QPushButton(icon(0xE713), "  " + t(pages[7]))
        self.settingsButton.setCheckable(True)
        self.settingsButton.setIconSize(QSize(19, 19))
        self.settingsButton.setStyleSheet("""
            QPushButton { background:#122c3b; color:white; text-align:left;
                          padding:12px 19px; border:1px solid #416073; border-radius:9px }
            QPushButton:hover, QPushButton:focus { border-color:#27b99d }
            QPushButton:checked { background:#087868 }
        """)
        self.settingsButton.clicked.connect(lambda: self.nav.setCurrentRow(7))
        self.settingsButton.clicked.connect(lambda: self.settingsButton.setChecked(True))
        side.addWidget(self.settingsButton)
        self.nav.currentRowChanged.connect(lambda i: self.settingsButton.setChecked(i == 7))
        self.host = QVBoxLayout()
        main.addLayout(self.host, 1)
        self.nav.currentRowChanged.connect(self.render)
        self.nav.setCurrentRow(page)

    def newProject(self):
        dialog = management.NewProject(self)
        if dialog.exec():
            self.select(dialog.project)

    def theme(self):
        self.dark = not self.dark
        self.cfg.setValue("dark", str(int(self.dark)))
        self.build(self.nav.currentRow())

    def language(self, code=None):
        widgets.nl = i18n.select(code or ("en" if widgets.nl else "nl"))
        self.cfg.setValue("language020", i18n.current.upper())
        self.build(self.nav.currentRow())

    def help(self):
        QMessageBox.information(
            self,
            t('ui.user_guide'),
            "\n".join(f"{j + 1}. " + t(s) for j, s in enumerate(steps))
            + "\n\n"
            + t(
                'ui.open_a_file_and_choose_a_new'
            ),
        )

    def advanced(self):
        if not self.p:
            return
        d = QDialog(self)
        d.setWindowTitle(t("Advanced GEDCOM Editor"))
        box = QVBoxLayout(d)
        c = combo(box, [])
        for r in self.tree.roots:
            c.addItem(join([r.tag, r.id, name(self.tree, r)]))
        button(box, 'ui.open', d.accept)
        if d.exec() and Editor(self, c.currentIndex()).exec():
            self.refresh()

    def examplePath(self):
        return Path(__file__).resolve().parents[1] / "examples" / "welcome.ged"

    def tryExample(self):
        path = (
            Path(QStandardPaths.writableLocation(QStandardPaths.AppLocalDataLocation))
            / "Examples"
        )
        path.mkdir(parents=True, exist_ok=True)
        self.select(
            Project(
                path
                / (datetime.datetime.now().strftime("Bennett-%Y%m%d-%H%M%S-%f.gcs")),
                self.examplePath(),
            )
        )

    def run(self):
        self.p.load()
        self.render(0) if self.nav.currentRow() == 0 else self.nav.setCurrentRow(0)
        self.statusBar().showMessage(t('ui.checks_complete'), 4000)

    def render(self, page):
        if getattr(self, "people_search", None) is not None:
            self.people_search.stop()
            self.all_people = self.pending = self.matches = self.ranks = None
        self.people_search = None
        if self.host.count():
            previous=self.host.takeAt(0).widget()
            previous.hide()
            previous.deleteLater()
        panel = QWidget()
        self.host.addWidget(panel)
        box = QVBoxLayout(panel)
        box.setContentsMargins(0, 0, 4, 0)
        box.setSpacing(12)
        self.page = page
        p = self.p
        if p:
            if (
                not hasattr(self, "tree")
                or self.tree.p is not p
                or getattr(self, "rendered", None) != p.head
            ):
                self.tree = Tree(p)
            self.rendered = p.head
        if page in (11,12) and p:
            heading(box,t(pages[page]))
            label(box,t('ui.review_evidence_before_adding_facts_external_searches'))
            primary(box,'assistant.ai_research_assistant',lambda:assistant.run(self,lambda:assistant.launch(self)))
            button(box,'assistant.research_discoveries',lambda:assistant.discover(self))
            self.discoveries=assistant.workspace(self,panel,box)
            return
        if page == 7:
            box = scroll(box)
            heading(box, t(pages[7]))
            controls=row(box)
            button(controls,'assistant.ai_providers',lambda:assistant.Manager(self).exec())
            button(controls,'assistant.research_sources',lambda:assistant.Manager(self,False).exec())
            g = section(box, t('ui.appearance'))
            bar = pairrow(g, t('ui.language'))
            codes = list(i18n.catalogs)
            c = QComboBox()
            bar.addWidget(c)
            c.addItems([i18n.catalogs[k]["_meta"]["name"] for k in codes])
            c.setCurrentIndex(codes.index(i18n.current))
            c.activated.connect(lambda j:self.language(codes[j]))
            button(bar,'ui.translation_folder',lambda:management.open_folder(i18n.ROOT))
            management.settings(self,box)
            button(
                g,
                'ui.use_light_theme'
                if self.dark
                else 'ui.use_dark_theme',
                self.theme,
            )
            if p:
                g = section(box, t('ui.current_project'))
                button(
                    g, 'ui.duplicate_detection', lambda: configure(self)
                )
                button(
                    g,
                    'ui.age_limits_and_date_estimates',
                    self.rules,
                )
                button(
                    g,
                    'forms.advanced_gedcom_editor',
                    self.advanced,
                )
            label(box, "GeneaCheck Studio  ·  " + VERSION)
            box.addStretch()
            return
        if not p:
            box.addStretch()
            label(
                box,
                t('ui.welcome_getting_started'),
                "font-weight:600;color:#16a38f",
            )
            label(
                box,
                t('ui.check_your_family_tree'),
                "font-size:26pt;font-weight:600",
            )
            label(
                box,
                t(
                    'ui.explore_your_records_check_dates_and_relationships'
                ),
            )
            bar = row(box)
            primary(bar,'project.new',self.newProject)
            button(bar, openTree, self.importFile)
            button(bar, openExisting, self.openFile)
            button(bar, example, self.tryExample)
            box.addSpacing(15)
            g = section(box, t('ui.how_it_works'))
            for j, s in enumerate(steps):
                label(g, f"  {j + 1}     " + t(s))
            box.addStretch()
            return
        if page in (0,8) and not self.tree.kind("INDI"):
            box.addStretch()
            heading(box,p.marks.get("_project",{}).get("name",p.path.stem))
            label(box,t('ui.start_your_family_tree_with_one_person'))
            primary(box,'person.add_first',lambda:self.create(""))
            box.addStretch()
            return
        bar = row(box)
        heading(bar, t(pages[page]))
        bar.addStretch()
        if page in (5, 9, 10):
            allowed = {
                5: ["sources", "checks"],
                9: ["documents"],
                10: ["tasks", "evidence"],
            }[page]
            mode = getattr(self, "sectionMode", "")
            if mode not in allowed:
                mode = allowed[0]
            self.sectionMode = mode
            if mode == "checks":
                heading(bar, t('library.source_checks'))
            if mode == "evidence":
                heading(bar, t('assistant.evidence'))
            self.library = Library(self, box, mode)
            return
        if page == 8:
            QApplication.setOverrideCursor(Qt.WaitCursor)
            try:
                self.graph = Graph(self, box)
            finally:
                QApplication.restoreOverrideCursor()
            return
        if page in (1, 2):
            primary(
                bar,
                'person.add' if page == 1 else 'ui.create_family',
                lambda: self.create("" if page == 1 else "family"),
            )
            if page == 2:
                button(bar, 'forms.add_child_alt', lambda: self.create("child"))
                button(bar, 'edit.delete', self.deleteFamily)
            if page == 1:
                button(
                    bar, 'ui.delete_person', lambda: self.create("delete")
                )
                for rel, desc in [
                    ("parent", 'ui.add_parent'),
                    ("partner", 'ui.add_partner'),
                    ("child", 'ui.add_child'),
                ]:
                    button(bar, desc, lambda rel=rel: self.create(rel))
        else:
            label(bar, p.path.name)
        if page == 6:
            button(bar, 'ui.merge_details', self.edit)
        if page == 4:
            button(bar, 'ui.matching_settings', lambda: configure(self))
        if page == 0:
            cards = row(box)
            for k, desc in [("INDI", pages[1]), ("FAM", pages[2]), ("SOUR", pages[5])]:
                c = label(cards, str(len(self.tree.kind(k))) + "   " + t(desc))
                c.setObjectName("card")
            heading(box, t('ui.checks_by_severity'))
        self.query = QLineEdit()
        self.query.setPlaceholderText(
            t('ui.search_by_person_or_keyword')
        )
        if page:
            box.addWidget(self.query)
        else:
            self.query.setParent(panel)
            self.query.hide()
        if page in (3, 4):
            filters = row(box)
            self.sev = combo(filters, ['ui.all_severities'] + severity)
            self.kind = combo(filters, ['ui.all_issue_types'])
            self.kind.addItems(
                sorted(
                    set(
                        title(r)
                        for r in p.results
                        + [x[1] for x in p.marks.get("_resolved", {}).values()]
                    )
                )
            )
            self.status = combo(
                filters,
                ['ui.current_findings'] + states + ['ui.all_statuses'],
            )
            self.person = combo(filters, ['ui.all_people'])
            self.person.addItems(
                list(
                    dict.fromkeys(
                        name(self.tree, r) for r in ordered(self.tree, "INDI")
                    )
                )
            )
            for c in [self.sev, self.kind, self.status, self.person]:
                c.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
                c.currentIndexChanged.connect(self.populate)
            if page == 4:
                self.sev.hide()
                self.kind.hide()
            self.review = QComboBox(panel)
            self.review.addItems(list(map(t, states[:3])))
            self.review.hide()
        virtual = page == 1 and len(self.tree.roots) >= 1000
        if virtual:
            from .people_table import PeopleTable
            self.table = a = PeopleTable(self.tree)
        else:
            self.table = a = QTableWidget()
        if page == 2:
            a.setContextMenuPolicy(Qt.CustomContextMenu)
            def familyMenu(pos):
                index = a.rowAt(pos.y())
                if index >= 0:
                    a.selectRow(index)
                    menu = QMenu(a)
                    menu.addAction(t("edit.delete"), self.deleteFamily)
                    menu.exec(a.viewport().mapToGlobal(pos))
            a.customContextMenuRequested.connect(familyMenu)
        box.addWidget(a, 1)
        a.setShowGrid(False)
        a.verticalHeader().hide()
        a.setSelectionBehavior(QAbstractItemView.SelectRows)
        a.setSelectionMode(QAbstractItemView.SingleSelection)
        a.setEditTriggers(QAbstractItemView.NoEditTriggers)
        a.setWordWrap(True)
        a.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        a.doubleClicked.connect(self.edit)
        if page in (1, 2):
            self.sort_col = 0
            self.sort_down = False
            h = a.horizontalHeader()
            h.setSectionsClickable(True)
            h.setSortIndicatorShown(True)
            h.sectionClicked.connect(self.sort_records)
        if virtual:
            self.people_search = QTimer(self.query)
            self.people_search.setSingleShot(True)
            self.people_search.timeout.connect(self.search_people)
            self.query.textChanged.connect(self.queue_people)
        elif page:
            self.query.textChanged.connect(self.populate)
        footer = row(box)
        self.info = label(footer, "")
        footer.addStretch()
        if page != 6:
            primary(
                footer,
                [
                    'ui.view_findings',
                    'graph.edit_person_alt',
                    'forms.edit_family',
                    'ui.review_issue',
                    'ui.compare_people',
                    'library.edit_source',
                ][page],
                self.edit,
            )
        self.populate()

    def refresh(self):
        self.render(self.nav.currentRow())

    def sort_records(self, col):
        self.sort_down = not self.sort_down if self.sort_col == col else False
        self.sort_col = col
        self.populate()

    def queue_people(self):
        self.people_search.stop()
        self.pending = iter(self.all_people)
        self.matches = []
        self.ranks = {}
        self.rows = []
        self.table.display([])
        self.info.setText("…")
        self.people_search.start(250)

    def search_people(self):
        from itertools import islice
        from .api import Core
        query = self.query.text().casefold()
        batch = list(islice(self.pending, 256)) if query else []
        if batch:
            nodes = [self.tree.roots[i] for i, _ in batch]
            self.ranks.update((n.i, Core.name_rank(hit)) for n, hit in Core.search_names(nodes, query))
            for node, pair in zip(nodes, batch):
                if (node.i in self.ranks or query in " ".join(pair[1]).casefold()
                        or query in node.line.body.casefold() + " ".join(n.value.casefold() for n in node.walk())):
                    self.matches.append(pair)
            self.info.setText(f"{len(self.matches)} …")
            self.people_search.start(1)
            return
        self.rows = self.matches if query else list(self.all_people)
        if self.sort_col == 0:
            self.rows.sort(key=lambda pair: self.ranks.get(pair[0], (True, 0)))
        self.table.display(self.rows)
        self.info.setText(str(len(self.rows)) + t('ui.entries') if self.rows else t('ui.no_matching_entries'))

    def populate(self, *args):
        p = self.p
        a = self.table
        page = self.page
        tree = self.tree
        rows = []
        q = self.query.text().casefold()
        ranks = {}
        virtual = page == 1 and self.people_search is not None
        if virtual:
            q = ""
        if q and page in (1, 2):
            from .api import Core
            ranks = {n.i: Core.name_rank(hit) for n, hit in
                     Core.search_names(tree.kind("INDI"), q)}

        def add(key, vals):
            if q in " ".join(map(str, vals)).casefold():
                rows.append((key, vals))

        if page == 0:
            heads = [
                'tables.severity',
                "Open",
                'presentation.reviewed',
                'presentation.accepted_exception',
                'ui.total',
            ]
            for j, desc in enumerate(severity):
                group = [p.marks.get(r[-1], 0) for r in p.results if r[0] == j]
                add(
                    j,
                    [
                        t(desc),
                        group.count(0),
                        group.count(1),
                        group.count(2),
                        len(group),
                    ],
                )
        if page in (1, 2, 5):
            heads = {
                1: [
                    'assistant.name',
                    'assistant.birth',
                    'assistant.death',
                    'discoveries.occupation',
                ],
                2: [
                    'ui.parents_partners',
                    'assistant.marriage',
                    'assistant.children',
                ],
                5: ['discoveries.source', 'forms.author', 'forms.publication'],
            }[page]
            for r in tree.kind({1: "INDI", 2: "FAM", 5: "SOUR"}[page]):
                vals = [name(tree, r)]
                if page == 1:
                    vals.extend([event(r, k) for k in ("BIRT", "DEAT", "OCCU")])
                elif page == 2:
                    vals.extend(
                        [
                            event(r, "MARR"),
                            join(name(tree, tree.find(n.value)) for n in r.all("CHIL")),
                        ]
                    )
                else:
                    vals.extend([r.val("AUTH"), r.val("PUBL")])
                people = [r] if page == 1 else [
                    tree.find(a.value) for a in r.kids if a.tag in ("HUSB", "WIFE", "CHIL")
                ]
                if ranks and any(p.i in ranks for p in people if p):
                    rows.append((r.i,vals))
                elif q and q in r.line.body.casefold() + " ".join(
                    n.value.casefold() for n in r.walk()
                ):
                    rows.append((r.i, vals))
                else:
                    add(r.i, vals)
        if page == 6:
            heads = ['ui.revision', 'ui.saved', 'ui.change']
            for j, stamp, desc in reversed(p.history()):
                add(j, [("● " if j == p.head else "") + str(j), stamp, history_label(desc)])
        if page in (3, 4):
            heads = [
                'tables.severity',
                'ui.issue_people',
                'ui.explanation_dates',
                "Status",
                'ui.action',
            ]
            items = [(r, p.marks.get(r[-1], 0), None) for r in p.results]
            if self.status.currentIndex() in (4, 5):
                items.extend(
                    (r, 3, (rev, note))
                    for rev, r, note in p.marks.get("_resolved", {}).values()
                )
            for item, state, archive in items:
                level, i, msg, detail, key = item
                if page == 4 and not msg.startswith("Possible duplicate"):
                    continue
                if self.sev.currentIndex() not in (
                    0,
                    level + 1,
                ) or self.status.currentIndex() not in (0, state + 1, 5):
                    continue
                if self.kind.currentIndex() and title(item) != self.kind.currentText():
                    continue
                source = tree
                if archive:
                    from types import SimpleNamespace

                    old = p.db.execute(
                        "select content from revisions where id=?", (archive[0],)
                    ).fetchone()[0]
                    source = Tree(SimpleNamespace(rs=parse(old), settings=p.settings))
                people, text, dates = describe(source, item)
                if msg.startswith("Possible duplicate") and not archive:
                    text = evidence(tree, related(tree, item)) or text
                if (
                    self.person.currentIndex()
                    and self.person.currentText() not in people
                ):
                    continue
                status = t(states[state])
                if not archive and p.marks.get("pair:" + key):
                    status += "\n" + t(
                        'forms.not_duplicates'
                        if p.marks["pair:" + key] == "different"
                        else 'report.deferred'
                    )
                add(
                    (item, archive),
                    [
                        t(severity[level]),
                        title(item) + "\n" + people,
                        join([text, dates], "\n"),
                        status,
                        "",
                    ],
                )
        if page in (1, 2):
            col = self.sort_col
            rows.sort(
                key=lambda pair: (
                    record_key(tree, tree.roots[pair[0]])
                    if col == 0
                    else fold(pair[1][col])
                ),
                reverse=self.sort_down,
            )
            if page == 1 and ranks and col == 0:
                rows.sort(key=lambda pair: ranks.get(pair[0], (True, 0)))
            a.horizontalHeader().setSortIndicator(
                col, Qt.DescendingOrder if self.sort_down else Qt.AscendingOrder
            )
        self.rows = rows
        if virtual:
            self.all_people = rows
            if self.query.text():
                self.queue_people()
                return
            self.people_search.stop()
            a.display(rows)
            self.info.setText(str(len(rows)) + t('ui.entries') if rows else t('ui.no_matching_entries'))
            return
        a.clear()
        a.setRowCount(0)
        a.setColumnCount(len(heads))
        a.setHorizontalHeaderLabels(list(map(t, heads)))
        a.setRowCount(len(rows))
        h = a.horizontalHeader()
        h.setSectionResizeMode(QHeaderView.Stretch)
        if page in (3, 4):
            for col, size in [(0, 126), (1, 215), (3, 122), (4, 148)]:
                h.setSectionResizeMode(col, QHeaderView.Fixed)
                a.setColumnWidth(col, size)
            h.setMinimumSectionSize(96)
        for n, (key, vals) in enumerate(rows):
            for j, v in enumerate(vals):
                cell = QTableWidgetItem(str(v))
                cell.setToolTip(escape_tooltip(str(v)))
                a.setItem(n, j, cell)
                if page in (1,2) and j==0:
                    from .names import NameDelegate
                    if n==0:
                        a.setItemDelegateForColumn(0,NameDelegate(a))
                    from .ordering import parts
                    record=tree.roots[key]
                    members=[record] if page==1 else [tree.find(x.value) for x in record.kids if x.tag in ("HUSB","WIFE")]
                    cell.setData(Qt.UserRole+1,[parts(m.get("NAME"))[0] if m else "" for m in members])
                if j == 0 and page in (0, 3, 4):
                    cell.setForeground(
                        QColor(
                            (
                                ["#ff9892", "#ffc980", "#8cc8ff", "#62decd"]
                                if self.dark
                                else ["#b43339", "#995700", "#245ea4", "#087567"]
                            )[key if page == 0 else key[0][0]]
                        )
                    )
            if page in (3, 4):
                b = QPushButton(
                    t(
                        'ui.review_issue'
                        if page == 3
                        else 'ui.compare'
                    )
                )
                b.clicked.connect(lambda _, n=n: self.editRow(n))
                a.setCellWidget(n, 4, b)
        a.verticalHeader().setMinimumSectionSize(48)
        a.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        if rows:
            a.selectRow(0)
        self.info.setWordWrap(False)
        self.info.setText(
            (
                t(
                    'ui.checks_complete_select_a_severity_to_explore'
                )
                if not page
                else str(len(rows)) + t('ui.entries')
            )
            if rows
            else t('ui.no_matching_entries')
        )

    def deleteFamily(self):
        index = self.table.currentRow()
        if index >= 0:
            from .widgets import delete_family
            delete_family(self, self.tree.roots[self.rows[index][0]].id)

    def create(self, rel):
        index = self.table.currentRow() if rel else -1
        anchor = (
            self.tree.roots[self.rows[index][0]].id
            if self.page == 1 and index >= 0 and rel
            else ""
        )
        if rel == "delete":
            from .graph import action

            if anchor and action(self, anchor, rel):
                self.refresh()
            return
        fid = ""
        if self.page == 2 and rel == "child":
            if index < 0:
                return
            f = self.tree.roots[self.rows[index][0]]
            fid = f.id
            anchor = f.val("HUSB") or f.val("WIFE")
        d = Creation(self, anchor, rel, fid)
        if d.exec():
            self.focusID = d.created
            if self.page == 0:
                self.nav.setCurrentRow(8)
            else:
                self.refresh()

    def editRow(self, n):
        self.table.selectRow(n)
        self.edit()

    def mark(self):
        item, _ = self.rows[self.table.currentRow()][0]
        self.p.change(
            "Review", marks=self.p.marks | {item[-1]: self.review.currentIndex()}
        )
        self.populate()

    def edit(self, *args):
        n = self.table.currentRow()
        page = self.page
        if page == 6 and n >= 0:
            history(self, self.rows[n][0])
            return
        if n < 0:
            return
        key = self.rows[n][0]
        if page == 0:
            self.nav.setCurrentRow(3)
            self.sev.setCurrentIndex(key + 1)
            return
        if page in (3, 4):
            item, archive = key
            if archive:
                QMessageBox.information(
                    self,
                    t(states[3]),
                    self.rows[n][1][1]
                    + "\n"
                    + self.rows[n][1][2]
                    + "\n"
                    + t('ui.last_detected_in_revision')
                    + str(archive[0])
                    + "\n"
                    + archive[1],
                )
                return
            d = (Comparison if item[2].startswith("Possible duplicate") else Form)(
                self, item[1], item
            )
        else:
            d = Form(self, key)
        if d.exec():
            self.tree = Tree(self.p)
            if page in (3, 4):
                for c, values in ((self.kind, {title(r) for r in self.p.results}),):
                    for v in sorted(values):
                        if c.findText(v) < 0:
                            c.addItem(v)
                current = self.person.currentText()
                self.person.blockSignals(True)
                self.person.clear()
                self.person.addItem(t('ui.all_people'))
                self.person.addItems(
                    list(
                        dict.fromkeys(
                            name(self.tree, r) for r in ordered(self.tree, "INDI")
                        )
                    )
                )
                self.person.setCurrentText(current)
                self.person.blockSignals(False)
            self.populate()

    def select(self, p):
        if self.p:
            self.p.db.close()
        self.statusBar().clearMessage()
        self.p = p
        self.sectionMode = ""
        self.focusID = ""
        self.build()
        from .mcp_review import start
        start(self)
        QTimer.singleShot(500,self,lambda:management.scheduled(self))

    def saveProject(self):
        self.statusBar().clearMessage()
        self.p.save()
        self.statusBar().showMessage(
            t('ui.project_saved') + " · " + self.p.path.name, 6000
        )

    def saveProjectAs(self):
        path, _ = QFileDialog.getSaveFileName(
            parent=self,
            caption=t('ui.save_project_as_alt'),
            dir=str(self.p.path.with_name(self.p.path.stem + "-copy.gcs")),
            filter="GeneaCheck (*.gcs)",
            options=QFileDialog.Option.DontConfirmOverwrite,
        )
        if path:
            if not path.lower().endswith(".gcs"):
                path += ".gcs"
            self.select(self.p.save_as(path))
            self.saveProject()

    def importFile(self):
        src = QFileDialog.getOpenFileName(self, "GEDCOM", "", "GEDCOM (*.ged);;*")[0]
        if src:
            path = QFileDialog.getSaveFileName(
                self, t('ui.new_project'), src + ".gcs", "GeneaCheck (*.gcs)"
            )[0]
            if path:
                self.select(
                    Project(
                        path if path.lower().endswith(".gcs") else path + ".gcs", src
                    )
                )

    def openFile(self):
        path = QFileDialog.getOpenFileName(
            self, "GeneaCheck", "", "GeneaCheck (*.gcs *.bak);;*"
        )[0]
        if path:
            self.select(Project(path))

    def rules(self):
        d = QDialog(self)
        d.setWindowTitle(t('ui.rules'))
        layout = QVBoxLayout(d)
        fields = {}
        for k in limits:
            bar = row(layout)
            bar.addWidget(QLabel(t(k)))
            v = QSpinBox()
            v.setRange(0, 9999)
            v.setValue(self.p.settings[k])
            bar.addWidget(v)
            fields[k] = v
        confirm(d, layout, d.accept)
        if d.exec():
            self.p.change(
                t('ui.rules'),
                settings=self.p.settings | {k: v.value() for k, v in fields.items()},
            )
            self.refresh()

    def step(self, n):
        self.p.change(step=n)
        self.refresh()

    def reload(self):
        self.p.load()
        self.refresh()
