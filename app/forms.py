from .widgets import *
from .ordering import ordered
from .presentation import *
from .tree import Tree, date_input
from .check import check
from .project import measurable
from PySide6.QtGui import QColor
from PySide6.QtCore import QSignalBlocker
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
    c.setEditable(True)
    c.setInsertPolicy(QComboBox.NoInsert)
    c.addItem(t("Select a person…|Kies iemand…"), "")
    for key, text in choices:
        c.addItem(text, key)
    if current and c.findData(current) < 0:
        c.addItem(t("Unlinked entry|Onbekende koppeling"), current)
    c.setCurrentIndex(max(0, c.findData(current)))
    # Keep display labels concise while matching either name order.
    for i in range(1, c.count()):
        text = c.itemText(i)
        surname, sep, given = text.split(" · ")[0].partition(", ")
        c.setItemData(
            i, text + (" " + given + " " + surname if sep else ""), Qt.UserRole + 1
        )

    class NameCompletion(QCompleter):
        def pathFromIndex(self, index):
            return index.data(Qt.DisplayRole)

    c.setCompleter(NameCompletion(c.model(), c))
    c.completer().setCaseSensitivity(Qt.CaseInsensitive)
    c.completer().setCompletionRole(Qt.UserRole + 1)
    c.completer().setFilterMode(Qt.MatchContains)
    c.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
    layout.addWidget(c, 1)
    return c


def chosen(c):
    if c.currentText() != c.itemText(c.currentIndex()) or c.currentIndex() < 0:
        raise ValueError("Select a search result first.|Kies eerst een zoekresultaat.")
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
            "Advanced GEDCOM Editor|Geavanceerde GEDCOM-editor",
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
                    self.notice(t("Save edits first.|Sla wijzigingen eerst op."))
                    return
                if action(
                    self,
                    r.id if r.tag == "INDI" else r.val("HUSB") or r.val("WIFE"),
                    "child",
                    r.id if r.tag == "FAM" else "",
                ):
                    self.accept()

            button(bar, "Add Child|Kind toevoegen", child)
        self.body = body = scroll(layout)
        from .kinship import repeats

        for role, ref in repeats(r):
            label(
                body,
                t("Repeated relationship · |Dubbele relatie · ")
                + name(tree, tree.find(ref)),
            )
            button(
                body,
                "Review repeated link|Dubbele koppeling bekijken",
                lambda role=role, ref=ref: self.resolveRepeat(role, ref),
            )

        if item:
            self.issue(body, item)
        elif r.tag == "INDI":
            self.person(body, r)
        elif r.tag == "FAM":
            self.family(body, r)
        else:
            g = section(body, t("Source details|Brongegevens"))
            for tag, key in [
                ("TITL", "Title|Titel"),
                ("AUTH", "Author|Auteur"),
                ("PUBL", "Publication|Publicatie"),
                ("TEXT", "Text|Tekst"),
                ("NOTE", "Notes|Notities"),
            ]:
                self.simple(g, r, tag, t(key))
        self.baseline = [
            (n, n.value, n.kids[:]) for root in tree.roots for n in root.walk()
        ]
        self.pending = self.nav[:]
        self.feedback = label(layout, "")
        self.feedback.hide()
        bar = row(layout)
        button(bar, "Cancel|Annuleren", self.reject)
        bar.addStretch()
        button(
            bar, "Validate Changes|Wijzigingen controleren", lambda: self.apply(False)
        )
        primary(
            bar, "Save Changes|Wijzigingen opslaan", lambda: self.apply(True)
        ).setDefault(True)
        for w in self.findChildren(QLineEdit):
            w.textChanged.connect(self.changed)
        for w in self.findChildren(QComboBox):
            w.currentIndexChanged.connect(self.changed)

    def changed(self, *_):
        if not self.dirty:
            self.setWindowTitle(
                self.windowTitle()
                + t(" — Unsaved changes| — Niet-opgeslagen wijzigingen")
            )
        self.dirty = True

    def go(self, i, advanced=False):
        if self.dirty:
            self.notice(
                t(
                    "Save or cancel your changes before opening another editor.|Sla wijzigingen eerst op of annuleer ze."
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
                    self.simple(g, n, "TYPE", t("Event name|Gebeurtenis"))
                v = n.value
                w = self.field(pairrow(g, t(events[k])), v)
                self.actions.append(lambda n=n, w=w: setattr(n, "value", w.text()))
                if not n.line.n:
                    self.nav.append((r, n))
            bar = pairrow(
                g,
                t("Date and place|Datum en plaats")
                if k in ("EVEN", "OCCU", "RESI")
                else t(events[k]),
            )
            for tag, hint in [("DATE", "Date|Datum"), ("PLAC", "Place|Plaats")]:
                val = n.val(tag) if n else ""
                w = self.field(bar, val, t(hint))
                w.setToolTip(
                    t(
                        "Examples: 1850, March 1850, 3 March 1850, about 1850, 1850–1855. Keep historical wording if uncertain.|Bijvoorbeeld 1850, MAR 1850, 3 MAR 1850, ABT 1850 of 1850–1855."
                    )
                    if tag == "DATE"
                    else t("Town, region, country|Plaats, regio, land")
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
                t("Save or cancel other edits first.|Sla andere wijzigingen eerst op.")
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
                or t("No annotation|Geen toelichting")
            )
            for i, n in enumerate(members)
        )
        if (
            QMessageBox.question(
                self,
                t("Review links|Koppelingen controleren"),
                name(tree, tree.find(x))
                + "\n"
                + details
                + "\n"
                + t(
                    "Keep one link and combine compatible annotations?|Eén koppeling behouden en toelichtingen combineren?"
                ),
            )
            != QMessageBox.Yes
        ):
            return
        try:
            self.p.change(
                t("Combine repeated links|Dubbele koppelingen combineren"),
                consolidate(tree, r, k, x),
            )
            self.accept()
        except ValueError as exc:
            self.notice(t(str(exc)))

    def openCitation(self, source, addr, existing):
        if self.dirty:
            self.notice(t("Save your edits first.|Sla wijzigingen eerst op."))
            return
        from .library import Cite

        if Cite(self, source, addr, existing).exec():
            self.accept()

    def details(self, g, r):
        self.simple(g, r, "NOTE", t("Notes|Notities"))
        label(g, t("Sources|Bronnen") + " · " + (sources(self.tree, r) or "—"))
        refs = [s for s in self.tree.kind("SOUR") if self.tree.find(s.id)]
        if refs:
            from .archive import addresses

            button(
                g,
                "+ Cite a record or event|+ Bron bij vermelding of gebeurtenis",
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
                        t("Open citation · |Citatie openen · ")
                        + name(self.tree, self.tree.find(n.value))
                    )
            c = combo(pairrow(g, t("Add source|Bron toevoegen")), ["—"])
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
                "Date and place · Enter a year, a date, “about 1850” or “1850–1855”.|Datum en plaats · Vul een jaar, datum, “ABT 1850” of “1850–1855” in."
            ),
        )
        for k in keys:
            self.eventfields(g, r, k)
        for k in events:
            if k not in keys:
                self.eventfields(g, r, k, False)

    def person(self, body, r):
        g = section(body, t("Personal information|Persoonsgegevens"))
        parts = r.val("NAME").split("/", 2)
        a = parts[0].strip()
        b = parts[1] if len(parts) > 1 else ""
        first = self.field(pairrow(g, t("Given names|Voornamen")), a)
        last = self.field(pairrow(g, t("Surname|Achternaam")), b)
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
                pairrow(g, t("Alternative name|Andere naam")),
                v,
                t("Add another name|Andere naam toevoegen"),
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
            pairrow(g, t("Sex|Geslacht")),
            ["—", "Male|Man", "Female|Vrouw", "Unknown|Onbekend", "Other|Anders"],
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
        g = section(body, t("Life events|Levensgebeurtenissen"))
        self.events(g, r, ["BIRT", "BAPM", "DEAT", "BURI", "OCCU", "RESI", "EVEN"])
        self.details(
            section(body, t("Additional information|Aanvullende informatie")), r
        )
        g = section(body, t("Family relationships|Gezinsrelaties"))
        for k, v in zip(factlabels[4:8], relatives(self.tree, r)):
            label(g, t(k) + " · " + (v or "—"))
        for f in self.tree.kind("FAM"):
            if any(n.value == r.id for n in f.kids if n.tag in roles) or any(
                n.value == f.id for n in r.kids if n.tag in ("FAMC", "FAMS")
            ):
                b = button(g, "", lambda f=f: self.go(f.i))
                b.setText(t("Edit family|Gezin bewerken") + " · " + name(self.tree, f))

    def family(self, body, r):
        g = section(
            body, t("Parents, partners and children|Ouders, partners en kinderen")
        )
        label(
            g,
            t(
                "Search by name. Saving updates both sides of each relationship together.|Zoek op naam. Opslaan werkt beide kanten van elke relatie bij."
            ),
        )
        self.repair = QCheckBox(
            t(
                "Restore missing links for listed members|Herstel ontbrekende koppelingen voor getoonde leden"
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
            "+ Add child|+ Kind toevoegen",
            lambda: self.link(self.childarea, "CHIL", ""),
        )
        self.events(
            section(
                body, t("Marriage and other events|Huwelijk en andere gebeurtenissen")
            ),
            r,
            ["MARR", "DIV", "EVEN"],
        )
        self.details(
            section(body, t("Additional information|Aanvullende informatie")), r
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
        button(bar, "Remove|Verwijderen", lambda: c.setCurrentIndex(0))
        self.links.append((k, c, ped, x, code if ped else ""))

    def issue(self, body, item):
        level, i, msg, detail, key = item
        people, text, dates = describe(self.tree, item)
        heading(body, t(severity[level]) + "   ·   " + people)
        label(body, text)
        label(
            body,
            t(
                "The entries conflict. Verify the original evidence before changing them.|De gegevens botsen. Controleer eerst de bronnen."
            )
            if level == 0
            else t(
                "Investigate the evidence. Historical circumstances may explain this finding.|Onderzoek de bronnen. Historische omstandigheden kunnen dit verklaren."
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
                    "Compare births · date and place|Vergelijk geboorten · datum en plaats"
                ),
            )
            for x in focus:
                n = self.tree.find(x)
                label(
                    g,
                    name(self.tree, n)
                    + "   ·   "
                    + (sources(self.tree, n) or t("No source|Geen bron")),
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
                label(g, t("Sources|Bronnen") + " · " + (sources(self.tree, n) or "—"))
                label(g, sources(self.tree, n, "NOTE"))
                button(
                    g,
                    "Open full person|Persoon openen"
                    if n.tag == "INDI"
                    else "Open full family|Gezin openen",
                    lambda n=n: self.go(n.i),
                )

    def decision(self, body, key):
        g = section(body, t("Review decision|Beoordeling"))
        label(
            g,
            t(
                "Open keeps it on your list. Reviewed records a check. Accepted Exception keeps a documented anomaly. Only a new check can mark it Resolved.|Open blijft op de lijst. Gecontroleerd legt controle vast. Aanvaarde uitzondering behoudt de afwijking. Alleen hercontrole kan een melding oplossen."
            ),
        )
        bar = row(g)
        self.status = combo(bar, states[:3])
        self.status.setCurrentIndex(self.p.marks.get(key, 0))
        self.note = self.field(
            bar, self.p.marks.get("note:" + key, ""), t("Review note|Toelichting")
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
            s.encode(self.p.codec)
            results = check(parse(s), self.p.settings)
            if not save:
                summary = "   ·   ".join(
                    t(v) + " " + str(sum(a[0] == j for a in results))
                    for j, v in enumerate(severity)
                )
                if self.item:
                    same = any(r[1:4] == self.item[1:4] for r in results)
                    result = (
                        "Still detected|Nog aanwezig"
                        if same
                        else "No longer detected|Niet meer gevonden"
                    )
                    if not same and not measurable(self.item, parse(s)):
                        result = "Dates missing or unreadable. Resolution cannot be confirmed.|Datums ontbreken of zijn onleesbaar. Oplossing niet bevestigd."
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
        heading(body, t("Compare two people|Twee personen vergelijken"))
        label(
            body,
            t(
                "Green = match     •     Amber = different     •     Gray = missing     ·     Merging requires confirmation.|Groen = gelijk     •     Oranje = anders     •     Grijs = ontbreekt     ·     Bevestiging vereist."
            ),
        )
        from .wizard import evidence, detail, labels

        heading(body, evidence(self.tree, group))
        bar = row(body)
        for j, n in enumerate(group):
            button(
                bar,
                "AB"[j] + t(" · View in Family Tree| · Bekijk in stamboom"),
                lambda n=n: self.locate(n),
            )
        primary(bar, "Start Merge|Samenvoegen starten", lambda: self.merge(group))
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
            b = QPushButton(t("Edit Person |Persoon bewerken ") + "AB"[j - 1])
            b.clicked.connect(lambda _, n=n: self.go(n.i))
            grid.addWidget(b, len(a), j)
            grid.setColumnStretch(j, 1)
        self.decision(body, item[-1])
        bar = row(body)
        button(bar, "Not duplicates|Geen dubbelen", lambda: self.decide(1))
        button(bar, "Review Later|Later beoordelen", lambda: self.decide(0))

    def locate(self, n):
        w = self.parent()
        if self.dirty:
            self.notice(t("Save your decision first.|Sla eerst je beoordeling op."))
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
            self.notice(t("Save your decision first.|Sla eerst je beoordeling op."))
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
