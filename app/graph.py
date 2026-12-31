from html import escape as escape_tooltip
from .forms import *
from .network import Network, create
from .matching import canonical, dictionary
from PySide6.QtCore import QTimer, QRectF, QPointF
from PySide6.QtGui import QCursor, QPen, QPainterPath, QPainter, QBrush
from collections import defaultdict
import re


def tree_actions(menu):
    groups = [
        [(2, 'graph.set_as_root')],
        [(0, 'graph.view_person'), (1, 'graph.edit_person_alt')],
        [
            (3, 'graph.view_parents'),
            (4, 'graph.view_partners'),
            (5, 'graph.view_children'),
            ("siblings", 'graph.view_siblings'),
        ],
        [(k, titles[k]) for k in ("father", "mother", "parents")]
        + [
            ("partner", 'graph.add_spouse_partner'),
            ("child", titles["child"]),
            ("sibling", titles["sibling"]),
        ],
        [
            ("link", titles["link"]),
            ("join", titles["join"]),
            ("research", 'nav.ai_research'),
            (9, 'graph.review_findings'),
        ],
        [("remove", titles["remove"]), ("delete", titles["delete"])],
    ]
    actions = {}
    for i, group in enumerate(groups):
        if i:
            menu.addSeparator()
        icon = menu.style().standardIcon(
            [
                QStyle.SP_DirHomeIcon,
                QStyle.SP_FileIcon,
                QStyle.SP_DirOpenIcon,
                QStyle.SP_FileDialogNewFolder,
                QStyle.SP_FileLinkIcon,
                QStyle.SP_TrashIcon,
            ][i]
        )
        for key, label in group:
            title = t(label)
            actions[
                menu.addAction(icon, title if key == "research" else title.capitalize())
            ] = key
    return actions


def choices(tree):
    from .work_progress import report

    families = {}
    prefixes = {"FAMC": t("graph.parents"), "FAMS": t("graph.family")}

    def family_label(link):
        if link.value not in families:
            families[link.value] = name(tree, tree.find(link.value))
        return prefixes[link.tag] + families[link.value]

    def people():
        for i, n in enumerate(ordered(tree, "INDI")):
            if i % 256 == 0:
                report("task.list", i, len(tree.roots))
            yield n

    return [
        (
            n.id,
            join(
                [
                    name(tree, n),
                    event(n, "BIRT"),
                    event(n, "DEAT"),
                    *(
                        family_label(r)
                        for r in n.kids
                        if r.tag in ("FAMC", "FAMS")
                    ),
                    n.id,
                ]
            ),
        )
        for n in people()
        if tree.find(n.id)
    ]


def years(n):
    def year(k):
        m = re.search(r"\b\d{3,4}\b", event(n, k))
        return m[0] if m else "?"

    return year("BIRT") + "  –  " + year("DEAT")


def selectPerson(box, tree, x=""):
    c = picker(box, choices(tree), x)
    c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    return c


from .expansion import propose, validate, detach, erase, members, require, roles

titles = {
    "": 'graph.add_person',
    "family": 'graph.create_family',
    "father": 'graph.add_father',
    "mother": 'graph.add_mother',
    "parent": 'graph.add_parent',
    "parents": 'graph.add_parents',
    "child": 'forms.add_child_alt',
    "sibling": 'graph.add_sibling',
    "spouse": 'graph.add_spouse',
    "partner": 'graph.add_partner',
    "join": 'graph.link_parental_family',
    "link": 'graph.link_existing_person',
    "remove": 'graph.remove_relationship',
    "delete": 'graph.delete_person',
}


def fields(layout, items):
    form = QFormLayout()
    form.setVerticalSpacing(7)
    layout.addLayout(form)
    result = {}
    for key, title in items:
        w = QLineEdit()
        form.addRow(t(title), w)
        result[key] = w
    return result


class Member(QWidget):
    def __init__(self, box, tree, title, allow=True, optional=False):
        super().__init__()
        box.addWidget(self)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 4, 0, 4)
        modebar = pairrow(layout, t(title))
        modebar.itemAt(0).widget().setVisible(allow)
        self.mode = combo(
            modebar,
            [
                'graph.create_new_person',
                'graph.link_existing_person',
            ]
            + (['graph.leave_open'] if optional else []),
        )
        self.mode.setVisible(allow)
        self.existing = selectPerson(layout, tree)
        self.existing.setMinimumWidth(280)
        self.panel = QWidget()
        layout.addWidget(self.panel)
        form = QVBoxLayout(self.panel)
        form.setContentsMargins(0, 0, 0, 0)
        self.warning = label(form, "", "color:#bb7915;font-weight:600")
        self.data = fields(
            form,
            [
                ("first", 'forms.given_names'),
                ("last", 'forms.surname'),
                ("alt", 'graph.alternative_names'),
            ],
        )
        self.sex = combo(
            pairrow(form, t('forms.sex')),
            ["—", 'forms.male', 'forms.female', 'forms.unknown'],
        )
        grid = QGridLayout()
        form.addLayout(grid)
        for i, k in enumerate(["", 'assistant.date', 'assistant.place']):
            grid.addWidget(QLabel(t(k)), 0, i)
        for i, (key, k) in enumerate(
            zip(
                ["BIRT", "BAPM", "DEAT", "BURI"],
                [
                    'assistant.birth',
                    'assistant.baptism',
                    'assistant.death',
                    'assistant.burial',
                ],
            ),
            1,
        ):
            grid.addWidget(QLabel(t(k)), i, 0)
            for j, suffix in enumerate(["", "place"], 1):
                w = QLineEdit()
                self.data[key + suffix] = w
                grid.addWidget(w, i, j)
        self.data["BIRT"].setPlaceholderText(
            t('graph.1850_about_1850_1840_1855')
        )
        self.data.update(
            fields(
                form,
                [
                    ("OCCU", 'discoveries.occupation'),
                    ("RESI", 'graph.residence'),
                    ("NOTE", 'archive.notes'),
                ],
            )
        )
        self.sources = []
        sources = ordered(tree, "SOUR")
        if sources:
            label(
                form,
                t(
                    'graph.sources_select_any_that_apply'
                ),
            )
            listing = QListWidget()
            listing.setStyleSheet("QListWidget::item{padding:3px}")
            listing.setFixedHeight(82)
            form.addWidget(listing)
            for n in sources:
                if tree.find(n.id):
                    item = QListWidgetItem(name(tree, n) + "  " + n.id, listing)
                    item.setCheckState(Qt.Unchecked)
                    self.sources.append((n.id, item))
        self.inputs = [self.data[k] for k in ("first", "last", "BIRT", "BIRTplace")]
        self.d = dictionary(tree.p.settings)
        self.people = [
            (canonical(n.val("NAME"), self.d), name(tree, n), event(n, "BIRT"))
            for n in tree.kind("INDI")
        ]
        for c in self.inputs[:2]:
            c.textChanged.connect(self.match)
        self.mode.currentIndexChanged.connect(self.switch)
        self.switch(0)
        if optional:
            self.mode.setCurrentIndex(2)

    def switch(self, i):
        self.panel.setVisible(i == 0)
        self.existing.setVisible(i == 1)

    def value(self):
        if self.mode.currentIndex() == 1:
            return chosen(self.existing)
        return dict(
            {k: w.text().strip() for k, w in self.data.items()},
            SEX=["", "M", "F", "U"][self.sex.currentIndex()],
            sources=[x for x, w in self.sources if w.checkState() == Qt.Checked],
        )

    def match(self):
        from difflib import SequenceMatcher

        key = canonical(" ".join(w.text() for w in self.inputs[:2]), self.d)
        matches = []
        if key:
            for k, v, b in self.people:
                if k == key or (
                    k[:2] == key[:2] and SequenceMatcher(None, k, key).ratio() > 0.84
                ):
                    matches.append(join([v, b]))
                    if len(matches) == 3:
                        break
        self.warning.setText(
            t('graph.possible_existing_match') + join(matches)
            if matches
            else ""
        )


def commit(w, tree, title):
    s, warnings = validate(tree)
    return review(w, tree.p, s, title, warnings)


def review(w, p, s, title, warnings, marks=None):
    if warnings:
        msg = "\n".join(t(r[2]) + " · " + r[3] for r in warnings)
        note, ok = QInputDialog.getMultiLineText(
            w,
            title,
            msg
            + "\n"
            + t(
                'graph.review_and_save_optional_explanation'
            ),
        )
        if not ok:
            return False
        if note.strip():
            title += " · " + note.strip()
    p.change(title, s, marks)
    return True


class Creation(QDialog):
    def __init__(self, w, anchor="", relation="", fid="", link=False):
        super().__init__(w)
        self.p = w.p
        self.tree = tree = Tree(w.p)
        self.rel = relation
        self.anchor = anchor
        self.setWindowTitle(t(titles["link" if link else relation]))
        self.resize(
            740,
            min(795, QApplication.primaryScreen().availableGeometry().height() - 75),
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 16, 22, 18)
        heading(layout, self.windowTitle())
        box = scroll(layout)
        self.base = self.fam = self.ped = self.slot = None
        self.events = {}
        if relation and relation != "family":
            self.base = selectPerson(pairrow(box, t('graph.for')), tree, anchor)
            self.fam = combo(pairrow(box, t('assistant.family')), [])
            self.fam.setSizeAdjustPolicy(
                QComboBox.AdjustToMinimumContentsLengthWithIcon
            )
            self.info = label(box, "")
            rolebar = pairrow(
                box,
                t(
                    'graph.new_parent_role'
                    if relation == "parent"
                    else 'graph.selected_person_s_role'
                ),
            )
            self.slot = combo(
                rolebar,
                [
                    'assistant.father_partner',
                    'assistant.mother_partner',
                ],
            )

            if relation not in ("spouse", "partner", "child", "parent"):
                self.slot.hide()
                rolebar.itemAt(0).widget().hide()
            if relation not in ("partner", "spouse"):
                self.ped = combo(
                    pairrow(box, t('graph.child_relationship')),
                    list(pedigrees.values()),
                )
            self.base.currentIndexChanged.connect(self.families)
            self.fam.currentIndexChanged.connect(self.role)
            self.families()
            if fid and not anchor:
                f = tree.find(fid)
                self.fam.addItem(name(tree, f) + " " + fid, fid)
                self.base.setPlaceholderText(
                    t('graph.no_recorded_parents')
                )
            if fid:
                self.fam.setCurrentIndex(self.fam.findData(fid))
                self.base.setEnabled(False)
                self.fam.setEnabled(False)
        if relation in ("partner", "spouse", "family"):
            group = section(
                box,
                t(
                    'graph.optional_events_leave_blank_if_undocumented'
                ),
            )
            self.events = fields(
                group,
                [
                    ("MARR", 'graph.marriage_date'),
                    ("MARRplace", 'graph.marriage_place'),
                    ("DIV", 'graph.divorce_date'),
                    ("DIVplace", 'graph.divorce_place'),
                    ("sep", 'graph.separation_notes'),
                ],
            )
        self.parts = []
        if relation != "join":
            labels = {
                "parents": ['discoveries.father', 'discoveries.mother'],
                "family": [
                    'graph.first_partner',
                    'graph.second_partner',
                ],
            }.get(relation, ['discoveries.person'])
            if len(labels) > 1:
                tabs = QTabWidget()
                box.addWidget(tabs)
            for j, title in enumerate(labels):
                if len(labels) > 1:
                    page = QWidget()
                    tabs.addTab(page, t(title))
                    target = QVBoxLayout(page)
                else:
                    target = box
                part = Member(
                    target, tree, title, bool(relation), relation == "family" and j == 1
                )
                self.parts.append(part)
                if link:
                    part.mode.setCurrentIndex(1)
            part = self.parts[0]

            self.mode, self.inputs, self.warning, self.existing = (
                part.mode,
                part.inputs,
                part.warning,
                part.existing,
            )
        box.addStretch()
        self.feedback = label(layout, "")
        bar = row(layout)
        button(bar, 'assistant.cancel', self.reject)
        bar.addStretch()
        self.submit = primary(bar, 'forms.save_changes', self.save)

    def role(self, *_):
        n = self.tree.find(self.base.currentData())
        f = self.tree.find(self.fam.currentData())
        self.slot.setCurrentIndex(
            int(
                bool(f.val("HUSB"))
                if f and self.rel == "parent"
                else n and n.val("SEX") == "F" or False
            )
        )
        self.slot.setEnabled(not f or self.rel == "parent")
        if self.ped:
            self.ped.setToolTip(
                t(
                    'graph.a_relationship_applies_to_the_whole_family'
                )
            )
        if f and self.rel in ("partner", "spouse", "child"):
            self.slot.setCurrentIndex(int(f.val("WIFE") == self.base.currentData()))

    def families(self, *_):
        self.fam.clear()
        self.fam.setPlaceholderText(t('graph.choose_a_family'))
        x = self.base.currentData()
        side = self.rel not in ("child", "partner", "spouse")
        related = [
            f
            for f in ordered(self.tree, "FAM")
            if any(v == x and (r == "CHIL") == side for r, v, _ in members(f))
        ]
        options = related
        if self.rel == "join":
            options = [f for f in ordered(self.tree, "FAM") if f not in related]
        else:
            self.fam.addItem(t('assistant.new_family'), "")
        for f in options:
            self.fam.addItem(join([name(self.tree, f), event(f, "MARR"), f.id]), f.id)
        if self.rel == "sibling":
            parents = {v for f in related for r, v, _ in members(f) if r != "CHIL"}
            for n in ordered(self.tree, "INDI"):
                if n.id in parents:
                    self.fam.addItem(
                        t(
                            'graph.half_sibling_shared_parent'
                        )
                        + name(self.tree, n)
                        + " "
                        + n.id,
                        "half:" + n.id,
                    )
        self.info.setText(
            t(
                'graph.existing_families_choose_carefully_adding_a_parent'
            )
            + " "
            + ", ".join(name(self.tree, f) for f in related)
            if related
            else ""
        )
        if self.rel == "sibling":
            self.info.setText(
                self.info.text()
                + t(
                    'graph.for_half_siblings_use_a_separate_family'
                )
            )
        self.fam.setCurrentIndex(0)
        if self.rel == "join" or len(related) > 1:
            self.fam.setCurrentIndex(-1)
        elif related and self.rel in ("child", "sibling", "father", "mother", "parent"):
            self.fam.setCurrentIndex(1)
        self.role()

    def save(self):
        try:
            if self.rel == "parents" and any(
                not part.mode.currentIndex() and not any(part.value().values())
                for part in self.parts
            ):
                if (
                    QMessageBox.question(
                        self,
                        self.windowTitle(),
                        t(
                            'graph.one_parent_form_is_empty_create_an'
                        ),
                        QMessageBox.Yes | QMessageBox.Cancel,
                        QMessageBox.Cancel,
                    )
                    != QMessageBox.Yes
                ):
                    return
            require(not self.fam or self.fam.currentIndex() >= 0)
            ped = list(pedigrees)[self.ped.currentIndex()] if self.ped else ""
            if not any(
                n.tag == "VERS" and n.value.startswith("7") for n in self.p.rs[0]
            ):
                ped = ped.lower()
            tr, self.created = propose(
                self.p,
                self.rel,
                chosen(self.base) if self.base else "",
                self.fam.currentData() if self.fam else "",
                [m.value() for m in self.parts if m.mode.currentIndex() != 2],
                roles[self.slot.currentIndex()] if self.slot else "HUSB",
                ped,
                {k: v.text().strip() for k, v in self.events.items()},
            )
            if commit(self, tr, self.windowTitle()):
                self.accept()
        except ValueError as e:
            self.feedback.setText(t(str(e)))


def action(w, x, rel, fid=""):
    tree = Tree(w.p)
    n = tree.find(x)
    try:
        if rel == "delete" and (not n or n.tag != "INDI"):
            raise ValueError(f"INDI {x!r} · missing or ambiguous GEDCOM ID")
        require((fid and rel == "child" and not x) or (n and n.tag == "INDI"))
        title = t(titles[rel])
        if rel == "remove":
            fs = [
                f for f in ordered(tree, "FAM") if any(v == x for _, v, _ in members(f))
            ]
            require(fs)
            choices = [
                join(
                    [
                        name(tree, f),
                        f.id,
                        ", ".join(
                            name(tree, tree.find(v))
                            for r, v, _ in members(f)
                            if r == "CHIL"
                        ),
                    ]
                )
                for f in fs
            ]
            value, ok = QInputDialog.getItem(
                w,
                title,
                t(
                    'graph.remove_this_person_from_which_family_everyone'
                )
                + "\n"
                + name(tree, n),
                choices,
                0,
                False,
            )
            if not ok:
                return False
            detach(tree, x, fs[choices.index(value)].id)
            return commit(w, tree, title)
        if rel == "delete":
            proposed = erase(w.p, x)
            details = []
            for r in tree.roots:
                if (
                    r == n
                    or any(x in a.value for a in r.walk())
                    or r.id
                    and any(a.value == r.id for a in n.walk())
                ):
                    details.append(
                        name(tree, r)
                        + "\n"
                        + "\n".join(a.tag + " " + a.value for a in r.walk())
                    )
            for k, items in w.p.research.items():
                if isinstance(items, dict):
                    details.extend(
                        k + " " + str(a) for a in items.values() if x in str(a)
                    )
            msg = QMessageBox(
                QMessageBox.Warning,
                title,
                name(tree, n)
                + "\n"
                + t(
                    'graph.delete_this_person_their_facts_notes_citations'
                ),
                QMessageBox.Yes | QMessageBox.Cancel,
                w,
            )
            summary = []
            for key, tag in [
                ('nav.sources', "SOUR"),
                ('archive.notes', "NOTE"),
                ('nav.documents', "OBJE"),
            ]:
                summary.append(
                    t(key) + " · " + str(sum(a.tag == tag for a in n.walk()))
                )
            summary.extend(
                name(tree, f) + " " + f.id
                for f in ordered(tree, "FAM")
                if any(v == x for _, v, _ in members(f))
            )
            for key, labeltext in [
                ("tasks", 'graph.tasks'),
                ("documents", 'graph.project_documents'),
                ("evidence", 'assistant.evidence'),
            ]:
                summary.extend(
                    t(labeltext) + " · " + str(a.get("title", a.get("caption", key)))
                    for a in w.p.research[key].values()
                    if x in str(a)
                )
            msg.setInformativeText("\n".join(summary))
            msg.setDetailedText("\n\n".join(details))
            msg.setDefaultButton(QMessageBox.Cancel)
            return msg.exec() == QMessageBox.Yes and commit(w, proposed, title)
        link = rel == "link"
        if link:
            options = ["father", "mother", "partner", "child", "sibling", "join"]
            labels = [t(titles[k]) for k in options]
            choice, ok = QInputDialog.getItem(
                w, title, t('graph.relationship'), labels, 0, False
            )
            if not ok:
                return False
            rel = options[labels.index(choice)]
        return Creation(w, x, rel, fid, link).exec()
    except ValueError as e:
        QMessageBox.warning(w, "GeneaCheck", t(str(e)))


class Canvas(QGraphicsView):
    def wheelEvent(self, e):
        self.zoom(1.16 if e.angleDelta().y() > 0 else 0.86)

    def zoom(self, k):
        if 0.03 < self.transform().m11() * k < 4:
            self.scale(k, k)

    def fit(self):
        if self.scene().items():
            self.fitInView(
                self.scene().itemsBoundingRect().adjusted(-24, -24, 24, 24),
                Qt.KeepAspectRatio,
            )


class Card(QGraphicsRectItem):
    def __init__(self, g, i):
        super().__init__(0, 0, 222, 102)
        self.g = g
        self.i = i
        self.setCursor(Qt.PointingHandCursor)

    def mousePressEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.g.select(self.i)
            if e.pos().y() > 67:
                if e.pos().x() > 163:
                    QTimer.singleShot(0, lambda: self.g.toggle(self.i))
                elif self.g.network.alerts[self.i]:
                    QTimer.singleShot(0, lambda: self.g.review(self.i))
        e.accept()

    def mouseDoubleClickEvent(self, e):
        QTimer.singleShot(0, lambda: self.g.edit(self.i))

    def contextMenuEvent(self, e):
        self.g.menu(self.i, e.screenPos())


class Graph:
    def __init__(self, w, box):
        self.w = w
        self.tree = w.tree
        if len(self.tree.roots) >= 10000:
            from .gui_task import calculate
            tree = self.tree
            self.network, options = calculate(w, lambda: (Network(tree), choices(tree)), "task.list")
        else:
            self.network, options = Network(w.tree), None
        self.closed = set()
        people = self.tree.kind("INDI")
        if not people:
            label(
                box,
                t(
                    'graph.create_a_person_in_people_first'
                ),
            )
            return
        n = self.tree.find(getattr(w, "focusID", "")) or people[0]
        self.root = self.current = n.i
        bar = row(box)
        self.search = picker(bar, options, n.id) if options is not None else selectPerson(bar, self.tree, n.id)
        self.search.setToolTip(
            t(
                'graph.type_part_of_a_name_select_a'
            )
        )
        button(bar, 'graph.set_as_root', self.searchRoot)
        self.mode = combo(
            bar,
            [
                'assistant.immediate_family',
                'assistant.ancestors',
                'graph.descendants',
                'graph.combined',
            ],
        )
        self.mode.setCurrentIndex(3)
        label(bar, t('graph.generations'))
        self.depth = QSpinBox()
        self.depth.setRange(1, 12)
        self.depth.setValue(3)
        bar.addWidget(self.depth)
        controls = row(box)
        self.selected = label(controls, "")
        self.selected.setWordWrap(False)
        controls.addStretch()
        button(controls, 'graph.edit_person', lambda: self.edit(self.current))
        self.actions_button = button(
            controls,
            'graph.actions',
            lambda: self.menu(self.current, QCursor.pos()),
        )
        button(controls, "−", lambda: self.view.zoom(0.82))
        button(controls, "+", lambda: self.view.zoom(1.22))
        button(controls, 'graph.fit', lambda: self.view.fit())
        self.showHints = QCheckBox(t('graph.suggestions'))
        controls.addWidget(self.showHints)
        self.suggestions = QWidget()
        self.suggestions.hide()
        suggestions = QHBoxLayout(self.suggestions)
        suggestions.setContentsMargins(0, 0, 0, 0)
        box.addWidget(self.suggestions)
        self.showHints.toggled.connect(self.suggestions.setVisible)
        self.showHints.setChecked(getattr(w, "suggestions", True))
        self.showHints.toggled.connect(lambda value: setattr(w, "suggestions", value))
        self.quick = {}
        for key in ("father", "mother", "partner", "child"):
            self.quick[key] = button(
                suggestions,
                "+ " + t(titles[key]),
                lambda key=key: self.expand(self.current, key),
            )
        suggestions.addStretch()
        self.view = Canvas()
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.scene = QGraphicsScene(self.view)
        self.view.setScene(self.scene)
        box.addWidget(self.view, 1)
        self.view.setDragMode(QGraphicsView.ScrollHandDrag)
        self.view.setRenderHint(QPainter.Antialiasing)
        self.view.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.hint = label(box, "")
        self.mode.currentIndexChanged.connect(self.draw)
        self.depth.valueChanged.connect(self.draw)
        self.draw()

    def searchRoot(self):
        try:
            self.setRoot(self.tree.find(chosen(self.search)).i)
        except (ValueError, AttributeError):
            self.hint.setText(t('graph.select_a_search_result'))

    def setRoot(self, i, mode=None):
        self.w.focusID = self.tree.roots[i].id
        self.root = self.current = i
        self.closed.clear()
        self.search.setCurrentIndex(self.search.findData(self.w.focusID))
        if mode != None:
            self.mode.setCurrentIndex(mode)
        self.draw()

    def toggle(self, i):
        self.closed.symmetric_difference_update({i})
        self.draw()

    def select(self, i):
        self.current = i
        for key, tag in [("father", "HUSB"), ("mother", "WIFE")]:
            self.quick[key].setVisible(
                not any(
                    f.val(tag)
                    for f in self.tree.kind("FAM")
                    if any(v.value == self.tree.roots[i].id for v in f.all("CHIL"))
                )
            )
        for j, c in self.cards.items():
            c.setPen(
                QPen(QColor("#15b29a" if i == j else "#7c9aa8"), 4 if i == j else 1)
            )
        self.selected.setText(
            t('graph.selected') + name(self.tree, self.tree.roots[i])
        )

    def draw(self, *_):
        self.scene.clear()
        self.cards = {}
        levels, links = self.network.visible(
            self.root, self.mode.currentIndex(), self.depth.value(), self.closed
        )
        self.visible_layout = (levels, links)
        rows = defaultdict(list)
        for i, k in levels.items():
            rows[k].append(i)
        from .kinship import layout

        coords, self.paths = layout(levels, links, self.tree)
        for kind, points, desc in self.paths:
            path = QPainterPath()
            path.moveTo(*points[0])
            for point in points[1:]:
                path.lineTo(*point)
            pen = QPen(QColor("#7196ac" if kind == "child" else "#179b89"), 2.3)
            if kind == "child" and desc not in ("", "BIRTH"):
                pen.setStyle(Qt.DashLine)
                pen.setColor(QColor("#cf852d"))
            if kind == "partners":
                pen.setStyle(Qt.DotLine)
            line = self.scene.addPath(path, pen)
            line.setToolTip(
                t(pedigrees.get(desc, 'forms.other'))
                if kind == "child"
                else t('assistant.marriage') + " " + escape_tooltip(desc)
                if kind == "marriage"
                else t("Partners")
            )
        for i, (x, y) in coords.items():
            n = self.tree.roots[i]
            c = Card(self, i)
            self.cards[i] = c
            self.scene.addItem(c)
            c.setPos(x, y)
            dark = self.w.dark
            from .kinship import card_color
            c.setBrush(
                QColor(
                    card_color(n.val("SEX"), dark)
                )
            )

            def text(s, dx, dy, color, size):
                z = QGraphicsSimpleTextItem(s, c)
                font = z.font()
                font.setPixelSize(size)
                font.setBold(True)
                z.setFont(font)
                z.setBrush(QColor(color))
                z.setPos(dx, dy)
                z.setAcceptedMouseButtons(Qt.NoButton)
                if z.boundingRect().width() > 196:
                    z.setScale(196 / z.boundingRect().width())

            c.setToolTip(
                escape_tooltip(name(self.tree, n))
                + "\n"
                + t(
                    'graph.double_click_to_edit_right_click_for'
                )
            )
            text(name(self.tree, n), 12, 10, "white" if dark else "#19384b", 17)
            text(
                years(n) + ("    " + t('graph.root') if i == self.root else ""),
                12,
                39,
                "#c7e9ef" if dark else "#395970",
                14,
            )
            alerts = self.network.alerts[i]
            if alerts:
                errors = sum(r[0] == 0 for r in alerts)
                text(
                    "!   "
                    + join(
                        [
                            str(count) + " " + t(word)
                            for count, word in [
                                (
                                    errors,
                                    'graph.error' if errors == 1 else 'graph.errors',
                                ),
                                (
                                    len(alerts) - errors,
                                    'graph.warning'
                                    if len(alerts) - errors == 1
                                    else 'graph.warnings',
                                ),
                            ]
                            if count
                        ]
                    ),
                    12,
                    73,
                    "#ffd595" if dark else "#98341d",
                    12,
                )
            text(
                "＋" if i in self.closed else "−",
                185,
                66,
                "white" if dark else "#066354",
                23,
            )
        self.select(self.current if self.current in levels else self.root)
        self.hint.setText(
            (
                t(
                    'graph.limit_reached_change_root_for_more'
                )
                if self.network.truncated
                else ""
            )
            + t(
                'graph.drag_to_pan_folds_a_branch_solid'
            )
        )
        self.scene.setSceneRect(
            self.scene.itemsBoundingRect().adjusted(-22, -22, 22, 22)
        )
        QTimer.singleShot(0, self.view, self.view.fit)

    def edit(self, i):
        if Form(self.w, i).exec():
            self.restore(i)

    def review(self, i):
        items = self.network.alerts[i]
        if not items:
            self.w.nav.setCurrentRow(3)
            self.w.person.setCurrentText(name(self.tree, self.tree.roots[i]))
            return
        item = items[0]
        if len(items) > 1:
            opts = [str(k + 1) + " · " + title(r) for k, r in enumerate(items)]
            opt, ok = QInputDialog.getItem(
                self.w,
                t('graph.review'),
                name(self.tree, self.tree.roots[i]),
                opts,
                0,
                False,
            )
            if not ok:
                return
            item = items[opts.index(opt)]
        cls = Comparison if item[2].startswith("Possible duplicate") else Form
        if cls(self.w, item[1], item).exec():
            self.w.refresh()

    def menu(self, i, pos):
        self.select(i)
        n = self.tree.roots[i]
        menu = QMenu(self.w)
        actions = tree_actions(menu)
        actions[menu.addAction(t("branch.title") + "…")] = "branch"
        for link in n.all("FAMS") + n.all("FAMC"):
            family = self.tree.find(link.value)
            if family and family.tag == "FAM":
                entry = menu.addAction(t("edit.delete") + " · " + name(self.tree, family) + " " + family.id)
                actions[entry] = ("family", family.id)
        a = menu.exec(pos)
        if not a:
            return
        j = actions[a]
        if j == "branch":
            from .branch_ui import BranchDialog

            if BranchDialog(self.w, n.id).exec():
                self.w.refresh()
            return
        if isinstance(j, tuple) and j[0] == "family":
            from .widgets import delete_family
            return delete_family(self.w, j[1])
        if j == "research":
            from . import assistant

            return assistant.run(self.w, lambda: assistant.launch(self.w, n.id))
        if j == "siblings":
            from .relations import Families

            peers = Families(self.tree).siblings(n)
            labels = {
                "sibling": 'discoveries.sibling',
                "full sibling": 'discoveries.full_sibling',
                "half sibling": 'discoveries.half_sibling',
            }
            if not peers:
                return QMessageBox.information(
                    self.w,
                    t('assistant.siblings'),
                    t('graph.no_known_siblings'),
                )
            dlg = QDialog(self.w)
            dlg.setWindowTitle(t('graph.view_siblings'))
            box = QVBoxLayout(dlg)
            items = QListWidget()
            box.addWidget(items)
            people = [p for p in ordered(self.tree, "INDI") if p in peers]
            items.addItems(
                [
                    join([name(self.tree, p), years(p), t(labels[peers[p]])])
                    for p in people
                ]
            )
            items.setCurrentRow(0)
            items.itemDoubleClicked.connect(lambda *_: dlg.accept())
            button(box, 'graph.set_as_root', dlg.accept)
            dlg.resize(550, 340)
            if dlg.exec() and items.currentRow() >= 0:
                self.setRoot(people[items.currentRow()].i)
            return
        if j == 0:
            QMessageBox.information(
                self.w,
                name(self.tree, n),
                "\n".join(
                    t(k) + " · " + v
                    for k, v in zip(factlabels, facts(self.tree, n))
                    if v
                ),
            )
        elif j == 1:
            self.edit(i)
        elif j == 2:
            self.setRoot(i)
        elif j in (3, 4, 5):
            self.setRoot(i, {3: 1, 4: 0, 5: 2}[j])
        elif j == 9:
            self.review(i)
        else:
            self.expand(i, j)

    def expand(self, i, key):
        if action(self.w, self.tree.roots[i].id, key):
            self.restore(i)

    def restore(self, i):
        center = self.view.mapToScene(self.view.viewport().rect().center())
        zoom = self.view.transform()
        x = self.tree.roots[i].id
        self.w.focusID = self.tree.roots[self.root].id
        self.w.refresh()
        g = self.w.graph
        if not hasattr(g, "view"):
            return
        g.showHints.setChecked(self.showHints.isChecked())
        g.depth.setValue(self.depth.value())
        g.mode.setCurrentIndex(self.mode.currentIndex())
        current = g.tree.find(x)
        if current and current.i in g.cards:
            g.select(current.i)
        QTimer.singleShot(
            0, g.view, lambda: (g.view.setTransform(zoom), g.view.centerOn(center))
        )
