from .widgets import *
from .ordering import ordered
from .presentation import *
from .tree import Tree, date_input
from .check import check
from .project import measurable
from PySide6.QtGui import QColor
from PySide6.QtCore import QSignalBlocker, QAbstractListModel, QModelIndex
from . import widgets


def label(layout, text, style=""):
    w = QLabel()
    w.setTextFormat(Qt.PlainText)
    w.setText(text)
    w.setWordWrap(True)
    w.setTextInteractionFlags(Qt.TextSelectableByMouse)
    if style:
        w.setStyleSheet(style)
    layout.addWidget(w)
    return w


def heading(layout, s):
    return label(layout, s, "font-size:14pt;font-weight:600;padding:5px 0")


def primary(layout, s, fn):
    b = button(layout, s, fn)
    b.setObjectName("main")
    return b


def scroll(layout):
    sc = QScrollArea()
    sc.setWidgetResizable(True)
    sc.setFrameShape(QFrame.NoFrame)
    w = QWidget()
    sc.setWidget(w)
    layout.addWidget(sc, 1)
    box = QVBoxLayout(w)
    box.setAlignment(Qt.AlignTop)
    box.setSpacing(12)
    return box


def picker(layout, choices, current):
    c = QComboBox()
    # Apply the window stylesheet while the model is empty. Reparenting a
    # populated combo prompts Qt to query every role of every entry.
    layout.addWidget(c, 1)
    c.view().setUniformItemSizes(True)
    c.setEditable(True)
    c.setInsertPolicy(QComboBox.NoInsert)
    entries = [("", t('forms.select_a_person')), *choices]
    selected = next((i for i, (key, _) in enumerate(entries) if key == current), 0)
    if current and not selected:
        selected = len(entries)
        entries.append((current, t('forms.unlinked_entry')))

    display_roles = (Qt.DisplayRole, Qt.EditRole)
    identity_role, search_role = Qt.UserRole, Qt.UserRole + 1

    class Choices(QAbstractListModel):
        # QComboBox.addItems inserts blank rows before assigning labels.
        def insertRows(self, row, count, parent=QModelIndex()):
            if parent.isValid() or count < 1 or not 0 <= row <= len(entries):
                return False
            self.beginInsertRows(parent, row, row + count - 1)
            entries[row:row] = [(None, "")] * count
            self.endInsertRows()
            return True

        def setData(self, index, value, role=Qt.EditRole):
            if not index.isValid() or not 0 <= index.row() < len(entries):
                return False
            key, text = entries[index.row()]
            if role in display_roles:
                entries[index.row()] = (key, str(value))
            elif role == identity_role:
                entries[index.row()] = (value, text)
            else:
                return False
            self.dataChanged.emit(index, index)
            return True

        def rowCount(self, parent=QModelIndex()):
            return 0 if parent.isValid() else len(entries)

        def data(self, index, role):
            if not index.isValid():
                return None
            key, text = entries[index.row()]
            if role in display_roles:
                return text
            if role == identity_role:
                return key
            if role == search_role:
                surname, sep, given = text.split(" · ")[0].partition(", ")
                return text + (" " + given + " " + surname if sep else "")

    c.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
    c.setModel(Choices(c))
    c.setCurrentIndex(selected)

    class NameCompletion(QCompleter):
        def pathFromIndex(self, index):
            return index.data(Qt.DisplayRole)

    c.setCompleter(NameCompletion(c.model(), c))
    c.completer().setCaseSensitivity(Qt.CaseInsensitive)
    c.completer().setCompletionRole(Qt.UserRole + 1)
    c.completer().setFilterMode(Qt.MatchContains)
    c.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    return c


def chosen(c):
    if c.currentText() != c.itemText(c.currentIndex()) or c.currentIndex() < 0:
        raise ValueError('forms.select_a_search_result_first')
    return c.currentData()


def section(box, text):
    g = QGroupBox(text.replace("&", "&&"))
    box.addWidget(g)
    return QVBoxLayout(g)


def pairrow(box, text):
    bar = row(box)
    l = QLabel(text)
    l.setMinimumWidth(140)
    bar.addWidget(l)
    return bar


class Form(QDialog):
    def __init__(self, parent, i, item=None):
        super().__init__(parent)
        self.p = p = parent.p
        self.i = i
        self.item = item
        self.tree = tree = Tree(p)
        self.root = r = tree.roots[i]
        self.actions = []
        self.fields = {}
        self.links = []
        self.nav = []
        self.dirty = False
        self.resize(990, 755)
        self.setWindowTitle(title(item) if item else name(tree, r))
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 16, 22, 18)
        bar = row(layout)
        heading(bar, self.windowTitle()).setWordWrap(False)
        bar.addStretch()
        button(
            bar,
            'forms.advanced_gedcom_editor',
            lambda: self.go(i, True),
        )
        if not item and r.tag in ("INDI", "FAM"):

            def child():
                from .graph import action

                if (
                    self.dirty
                    or getattr(self, "repair", None)
                    and self.repair.isChecked()
                ):
                    self.notice(t('forms.save_edits_first'))
                    return
                if action(
                    self,
                    r.id if r.tag == "INDI" else r.val("HUSB") or r.val("WIFE"),
                    "child",
                    r.id if r.tag == "FAM" else "",
                ):
                    self.accept()

            button(bar, 'forms.add_child_alt', child)
        self.body = body = scroll(layout)
        from .kinship import repeats

        for role, ref in repeats(r):
            label(
                body,
                t('forms.repeated_relationship')
                + name(tree, tree.find(ref)),
            )
            button(
                body,
                'forms.review_repeated_link',
                lambda role=role, ref=ref: self.resolveRepeat(role, ref),
            )

        if item:
            self.issue(body, item)
        elif r.tag == "INDI":
            self.person(body, r)
        elif r.tag == "FAM":
            self.family(body, r)
        else:
            g = section(body, t('forms.source_details'))
            for tag, key in [
                ("TITL", 'forms.title'),
                ("AUTH", 'forms.author'),
                ("PUBL", 'forms.publication'),
                ("TEXT", 'forms.text'),
                ("NOTE", 'archive.notes'),
            ]:
                self.simple(g, r, tag, t(key))
        self.baseline = [
            (n, n.value, n.kids[:]) for root in tree.roots for n in root.walk()
        ]
        self.pending = self.nav[:]
        self.feedback = label(layout, "")
        self.feedback.hide()
        bar = row(layout)
        button(bar, 'assistant.cancel', self.reject)
        bar.addStretch()
        button(
            bar, 'forms.validate_changes', lambda: self.apply(False)
        )
        primary(
            bar, 'forms.save_changes', lambda: self.apply(True)
        ).setDefault(True)
        for w in self.findChildren(QLineEdit):
            w.textChanged.connect(self.changed)
        for w in self.findChildren(QComboBox):
            w.currentIndexChanged.connect(self.changed)

    def changed(self, *_):
        if not self.dirty:
            self.setWindowTitle(
                self.windowTitle()
                + t('forms.unsaved_changes')
            )
        self.dirty = True

    def go(self, i, advanced=False):
        if self.dirty:
            self.notice(
                t(
                    'forms.save_or_cancel_your_changes_before_opening'
                )
            )
            return
        d = Editor(self, i) if advanced else Form(self, i)
        if d.exec():
            self.accept()

    def notice(self, s):
        self.feedback.setText(s)
        self.feedback.show()

    def field(self, bar, v, placeholder=""):
        w = QLineEdit(v)
        w.setPlaceholderText(placeholder)
        w.setAccessibleName(placeholder)
        w.setMaxLength(max(len(v) + 1000, 32767))
        bar.addWidget(w, 1)
        return w

    def simple(self, g, r, k, text):
        for n in r.all(k) or [None]:
            v = n.value if n else ""
            if v.startswith("@"):
                label(g, text + " · " + sources(self.tree, r, k))
                continue
            w = self.field(pairrow(g, text), v, text)
            self.fields.setdefault((r, k), w)

            def sync(w=w, v=v, n=n):
                if w.text() == v:
                    return
                if n:
                    n.value = w.text()
                else:
                    r.put(k, w.text())

            self.actions.append(sync)

    def eventfields(self, g, r, k, allow=True):
        ns = r.all(k)
        if not ns and not allow:
            return
        for n in ns or [None]:
            if k in ("EVEN", "OCCU", "RESI"):
                n = n or r.add(k)
                if k == "EVEN":
                    self.simple(g, n, "TYPE", t('forms.event_name'))
                v = n.value
                w = self.field(pairrow(g, t(events[k])), v)
                self.actions.append(lambda n=n, w=w: setattr(n, "value", w.text()))
                if not n.line.n:
                    self.nav.append((r, n))
            bar = pairrow(
                g,
                t('forms.date_and_place')
                if k in ("EVEN", "OCCU", "RESI")
                else t(events[k]),
            )
            for tag, hint in [("DATE", 'assistant.date'), ("PLAC", 'assistant.place')]:
                val = n.val(tag) if n else ""
                w = self.field(bar, val, t(hint))
                w.setToolTip(
                    t(
                        'forms.examples_1850_march_1850_3_march_1850'
                    )
                    if tag == "DATE"
                    else t('forms.town_region_country')
                )
                self.fields.setdefault((r.i, k, tag), w)

                def sync(w=w, tag=tag, n=n, val=val):
                    if w.text() != val:
                        target = n or r.get(k) or r.add(k)
                        target.put(
                            tag, date_input(w.text()) if tag == "DATE" else w.text()
                        )

                self.actions.append(sync)

    def resolveRepeat(self, k, x):
        if self.dirty:
            self.notice(
                t('forms.save_or_cancel_other_edits_first')
            )
            return
        from .kinship import consolidate

        tree = Tree(self.p)
        r = tree.roots[self.i]
        members = [n for n in r.all(k) if n.value == x]
        details = "\n".join(
            str(i + 1)
            + " · "
            + (
                join([child.value for child in n.walk() if child != n])
                or t('forms.no_annotation')
            )
            for i, n in enumerate(members)
        )
        if (
            QMessageBox.question(
                self,
                t('forms.review_links'),
                name(tree, tree.find(x))
                + "\n"
                + details
                + "\n"
                + t(
                    'forms.keep_one_link_and_combine_compatible_annotations'
                ),
            )
            != QMessageBox.Yes
        ):
            return
        try:
            self.p.change(
                t('forms.combine_repeated_links'),
                consolidate(tree, r, k, x),
            )
            self.accept()
        except ValueError as exc:
            self.notice(t(str(exc)))

    def openCitation(self, source, addr, existing):
        if self.dirty:
            self.notice(t('forms.save_your_edits_first'))
            return
        from .library import Cite

        if Cite(self, source, addr, existing).exec():
            self.accept()

    def details(self, g, r):
        self.simple(g, r, "NOTE", t('archive.notes'))
        label(g, t('nav.sources') + " · " + (sources(self.tree, r) or "—"))
        refs = [s for s in self.tree.kind("SOUR") if self.tree.find(s.id)]
        if refs:
            from .archive import addresses

            button(
                g,
                'forms.cite_a_record_or_event',
                lambda: self.openCitation("", r.id, False),
            )
            for key, n in addresses(r):
                if n.tag == "SOUR" and self.tree.find(n.value):
                    btn = button(
                        g,
                        "",
                        lambda n=n, key=key: self.openCitation(n.value, key, True),
                    )
                    btn.setText(
                        t('forms.open_citation')
                        + name(self.tree, self.tree.find(n.value))
                    )
            c = combo(pairrow(g, t('forms.add_source')), ["—"])
            for s in refs:
                c.addItem(name(self.tree, s), s.id)

            def cite():
                if c.currentData() and c.currentData() not in [
                    n.value for n in r.all("SOUR")
                ]:
                    r.add("SOUR", c.currentData())

            self.actions.append(cite)
        label(g, sources(self.tree, r, "NOTE"))

    def events(self, g, r, keys):
        label(
            g,
            t(
                'forms.date_and_place_enter_a_year_a'
            ),
        )
        for k in keys:
            self.eventfields(g, r, k)
        for k in events:
            if k not in keys:
                self.eventfields(g, r, k, False)

    def person(self, body, r):
        g = section(body, t('forms.personal_information'))
        parts = r.val("NAME").split("/", 2)
        a = parts[0].strip()
        b = parts[1] if len(parts) > 1 else ""
        first = self.field(pairrow(g, t('forms.given_names')), a)
        last = self.field(pairrow(g, t('forms.surname')), b)
        self.given = first
        self.surname = last

        def sync():
            if (first.text(), last.text()) != (a, b):
                r.put(
                    "NAME",
                    first.text()
                    + " /"
                    + last.text()
                    + "/"
                    + (parts[2] if len(parts) > 2 else ""),
                )
                for k, v in [("GIVN", first.text()), ("SURN", last.text())]:
                    if r.get("NAME").get(k):
                        r.get("NAME").put(k, v)

        self.actions.append(sync)
        for n in r.all("NAME")[1:] + [None]:
            v = n.value.replace("/", "") if n else ""
            w = self.field(
                pairrow(g, t('discoveries.alternative_name')),
                v,
                t('forms.add_another_name'),
            )

            def alt(n=n, w=w, v=v):
                if w.text() != v:
                    if n:
                        n.value = w.text()
                    elif w.text():
                        new = r.add("NAME", w.text())
                        if new not in [a[1] for a in self.nav]:
                            self.nav.append((r, new))

            self.actions.append(alt)
        sex = combo(
            pairrow(g, t('forms.sex')),
            ["—", 'forms.male', 'forms.female', 'forms.unknown', 'forms.other'],
        )
        codes = ["", "M", "F", "U", "X"]
        if r.val("SEX") not in codes:
            codes.append(r.val("SEX"))
            sex.addItem(codes[-1])
        sex.setCurrentIndex(codes.index(r.val("SEX")))
        self.actions.append(
            lambda: (
                r.put("SEX", codes[sex.currentIndex()])
                if codes[sex.currentIndex()] != r.val("SEX")
                else None
            )
        )
        g = section(body, t('forms.life_events'))
        self.events(g, r, ["BIRT", "BAPM", "DEAT", "BURI", "OCCU", "RESI", "EVEN"])
        self.details(
            section(body, t('forms.additional_information')), r
        )
        g = section(body, t('forms.family_relationships'))
        for k, v in zip(factlabels[4:8], relatives(self.tree, r)):
            label(g, t(k) + " · " + (v or "—"))
        for f in self.tree.kind("FAM"):
            if any(n.value == r.id for n in f.kids if n.tag in roles) or any(
                n.value == f.id for n in r.kids if n.tag in ("FAMC", "FAMS")
            ):
                b = button(g, "", lambda f=f: self.go(f.i))
                b.setText(t('forms.edit_family') + " · " + name(self.tree, f))

    def family(self, body, r):
        g = section(
            body, t('forms.parents_partners_and_children')
        )
        label(
            g,
            t(
                'forms.search_by_name_saving_updates_both_sides'
            ),
        )
        self.repair = QCheckBox(
            t(
                'forms.restore_missing_links_for_listed_members'
            )
        )
        g.addWidget(self.repair)
        from .graph import choices

        self.choices = choices(self.tree)
        for k in roles:
            for n in r.all(k) or ([None] if k != "CHIL" else []):
                self.link(g, k, n.value if n else "")
        self.childarea = QVBoxLayout()
        g.addLayout(self.childarea)
        button(
            g,
            'forms.add_child',
            lambda: self.link(self.childarea, "CHIL", ""),
        )
        self.events(
            section(
                body, t('forms.marriage_and_other_events')
            ),
            r,
            ["MARR", "DIV", "EVEN"],
        )
        self.details(
            section(body, t('forms.additional_information')), r
        )

    def link(self, g, k, x):
        bar = pairrow(g, t(roles[k]))
        c = picker(bar, self.choices, x)
        ped = None
        if k == "CHIL":
            person = self.tree.find(x)
            code = (
                next(
                    (
                        n.val("PEDI")
                        for n in person.all("FAMC")
                        if n.value == self.root.id
                    ),
                    "",
                )
                if person
                else ""
            )
            ped = combo(bar, [])
            for key, desc in pedigrees.items():
                ped.addItem(t(desc), key)
            if ped.findData(code.upper()) < 0:
                ped.addItem(code, code)
            ped.setCurrentIndex(
                max(
                    0,
                    ped.findData(code.upper())
                    if code.upper() in pedigrees
                    else ped.findData(code),
                )
            )
            c.currentIndexChanged.connect(lambda: ped.setCurrentIndex(0))
        button(bar, 'assistant.remove', lambda: c.setCurrentIndex(0))
        self.links.append((k, c, ped, x, code if ped else ""))

    def issue(self, body, item):
        level, i, msg, detail, key = item
        people, text, dates = describe(self.tree, item)
        heading(body, t(severity[level]) + "   ·   " + people)
        label(body, text)
        label(
            body,
            t(
                'forms.the_entries_conflict_verify_the_original_evidence'
            )
            if level == 0
            else t(
                'forms.investigate_the_evidence_historical_circumstances_may_explain'
            ),
        )
        self.decision(body, key)
        group = related(self.tree, item)
        focus = detail.split(" → ")
        if (
            len(focus) == 2
            and all(self.tree.find(x) for x in focus)
            and self.root.tag == "FAM"
        ):
            g = section(
                body,
                t(
                    'forms.compare_births_date_and_place'
                ),
            )
            for x in focus:
                n = self.tree.find(x)
                label(
                    g,
                    name(self.tree, n)
                    + "   ·   "
                    + (sources(self.tree, n) or t('forms.no_source')),
                )
                self.eventfields(g, n, "BIRT")
        for n in group:
            role = next(
                (
                    t(roles[a.tag])
                    for a in self.root.kids
                    if a.tag in roles and a.value == n.id
                ),
                "",
            )
            g = section(body, join([role, name(self.tree, n)]))
            if n.tag in ("INDI", "FAM"):
                for k in (
                    ["BIRT", "DEAT", "BURI", "BAPM"]
                    if n.tag == "INDI"
                    else ["MARR", "DIV"]
                ):
                    if (n.i, k, "DATE") not in self.fields:
                        self.eventfields(g, n, k, k in ("BIRT", "DEAT", "MARR"))
                for k in events:
                    if k not in ("BIRT", "DEAT", "BURI", "BAPM", "MARR", "DIV"):
                        self.eventfields(g, n, k, False)
                label(g, t('nav.sources') + " · " + (sources(self.tree, n) or "—"))
                label(g, sources(self.tree, n, "NOTE"))
                button(
                    g,
                    'forms.open_full_person'
                    if n.tag == "INDI"
                    else 'forms.open_full_family',
                    lambda n=n: self.go(n.i),
                )

    def decision(self, body, key):
        g = section(body, t('forms.review_decision'))
        label(
            g,
            t(
                'forms.open_keeps_it_on_your_list_reviewed'
            ),
        )
        bar = row(g)
        self.status = combo(bar, states[:3])
        self.status.setCurrentIndex(self.p.marks.get(key, 0))
        self.note = self.field(
            bar, self.p.marks.get("note:" + key, ""), t('forms.review_note')
        )

    def draft(self):
        for n, value, kids in self.baseline:
            n.value = value
            n.kids = kids[:]
        self.nav = self.pending[:]
        for fn in self.actions:
            fn()
        for parent, n in self.nav:
            if not n.value and not n.kids and n in parent.kids:
                parent.kids.remove(n)
            elif (n.value or n.kids) and n not in parent.kids:
                parent.kids.append(n)
        if self.links:
            import copy

            tree = Tree(self.p)
            tree.roots, tree.index = copy.deepcopy((self.tree.roots, self.tree.index))
            values = []
            for k, c, ped, x, old in self.links:
                y = chosen(c)
                if y:
                    v = ped.currentData() if ped else None
                    if ped and old.upper() == v and x == y:
                        v = None
                    if v and not any(
                        l.tag == "VERS" and l.value.startswith("7")
                        for l in self.p.rs[0]
                    ):
                        v = v.lower()
                    values.append((k, y, v))
            if self.repair.isChecked() or any(
                chosen(c) != x
                or (
                    ped
                    and ped.currentData() != old.upper()
                    and ped.currentData() != old
                )
                for k, c, ped, x, old in self.links
            ):
                tree.family(tree.roots[self.i], values)
            return tree.text()
        return self.tree.text()

    def apply(self, save):
        try:
            s = self.draft()
            from .ged_encoding import encoded
            encoded(s, self.p.codec, self.p.bom)
            results = check(parse(s), self.p.settings)
            if not save:
                summary = "   ·   ".join(
                    t(v) + " " + str(sum(a[0] == j for a in results))
                    for j, v in enumerate(severity)
                )
                if self.item:
                    same = any(r[1:4] == self.item[1:4] for r in results)
                    result = (
                        'forms.still_detected'
                        if same
                        else 'forms.no_longer_detected'
                    )
                    if not same and not measurable(self.item, parse(s)):
                        result = 'forms.dates_missing_or_unreadable_resolution_cannot_be'
                    summary = t(result) + "   ·   " + summary
                self.notice(summary)
                return
            marks = self.p.marks.copy()
            if self.item:
                key = self.item[-1]
                marks[key] = self.status.currentIndex()
                marks["note:" + key] = self.note.text()
                if self.status.currentIndex() != self.p.marks.get(key, 0):
                    marks.pop("pair:" + key, None)
            if s != self.p.s or marks != self.p.marks:
                if (
                    self.isVisible()
                    and s != self.p.s
                    and self.root.tag in ("INDI", "FAM")
                ):
                    from .expansion import differences
                    from .graph import review

                    if not review(
                        self,
                        self.p,
                        s,
                        self.windowTitle(),
                        differences(self.p, s)[1],
                        marks,
                    ):
                        return
                else:
                    self.p.change(self.windowTitle(), s, marks)
            self.accept()
        except (ValueError, OSError) as exc:
            self.notice(t(str(exc)))


class Comparison(Form):
    def issue(self, body, item):
        group = related(self.tree, item)
        if len(group) != 2 or any(n.tag != "INDI" for n in group):
            return super().issue(body, item)
        heading(body, t('forms.compare_two_people'))
        label(
            body,
            t(
                'forms.green_match_amber_different_gray_missing_merging'
            ),
        )
        from .wizard import evidence, detail, labels

        heading(body, evidence(self.tree, group))
        bar = row(body)
        for j, n in enumerate(group):
            button(
                bar,
                "AB"[j] + t('forms.view_in_family_tree'),
                lambda n=n: self.locate(n),
            )
        primary(bar, 'forms.start_merge', lambda: self.merge(group))
        grid = QGridLayout()
        body.addLayout(grid)
        a, b = [detail(self.tree, n) for n in group]
        self.matches = []
        for j, (k, x, y) in enumerate(zip(labels, a, b)):
            if j >= 10 and not x and not y:
                continue
            grid.addWidget(QLabel(t(k)), j, 0)
            m = 0 if not x or not y else 1 if x.casefold() == y.casefold() else 2
            self.matches.append(m)
            for col, v in enumerate((x, y), 1):
                w = QLabel()
                w.setTextFormat(Qt.PlainText)
                w.setText(v or "—")
                w.setWordWrap(True)
                w.setStyleSheet(
                    "color:#142d39;padding:7px;border-radius:4px;background:"
                    + ["#e1e6eb", "#c7efde", "#ffe0ab"][m]
                )
                grid.addWidget(w, j, col)
        for j, n in enumerate(group, 1):
            b = QPushButton(t('forms.edit_person') + "AB"[j - 1])
            b.clicked.connect(lambda _, n=n: self.go(n.i))
            grid.addWidget(b, len(a), j)
            grid.setColumnStretch(j, 1)
        self.decision(body, item[-1])
        bar = row(body)
        button(bar, 'forms.not_duplicates', lambda: self.decide(1))
        button(bar, 'forms.review_later', lambda: self.decide(0))

    def locate(self, n):
        w = self.parent()
        if self.dirty:
            self.notice(t('forms.save_your_decision_first'))
            return
        self.reject()
        w.focusID = n.id
        if w.nav.currentRow() == 8:
            w.refresh()
        else:
            w.nav.setCurrentRow(8)

    def merge(self, group):
        from .wizard import Wizard

        if self.dirty:
            self.notice(t('forms.save_your_decision_first'))
            return
        try:
            if Wizard(self, group).exec():
                self.accept()
        except ValueError as exc:
            self.notice(t(str(exc)))

    def decide(self, v):
        self.status.setCurrentIndex(v)
        key = self.item[-1]
        note = self.note.text()
        self.p.change(
            self.windowTitle(),
            marks=self.p.marks
            | {
                key: v,
                "note:" + key: note,
                "pair:" + key: "different" if v else "deferred",
            },
        )
        self.accept()
