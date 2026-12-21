from PySide6.QtCore import QSettings, Qt
from PySide6.QtWidgets import *

from .check import limits
from .core import Line, parse, replace
from .project import Path, Project


class QComboBox(QComboBox):
    """Wheel input belongs to the surrounding scroll area unless the popup is open."""

    def wheelEvent(self, event):
        if self.view().isVisible():
            super().wheelEvent(event)
        else:
            event.ignore()


nl = False


def t(s):
    return s.split("|")[int(nl)] if "|" in s else s


def button(layout, s, fn):
    b = QPushButton(t(s))
    b.clicked.connect(lambda: fn())
    layout.addWidget(b)
    return b


def row(layout):
    box = QHBoxLayout()
    layout.addLayout(box)
    return box


def combo(layout, values):
    box = QComboBox()
    box.addItems([t(v) for v in values])
    layout.addWidget(box)
    return box


def confirm(d, layout, fn):
    b = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
    b.button(QDialogButtonBox.Save).setText(t("Save|Opslaan"))
    b.button(QDialogButtonBox.Cancel).setText(t("Cancel|Annuleren"))
    b.accepted.connect(fn)
    b.rejected.connect(d.reject)
    layout.addWidget(b)


tags = [
    "NAME",
    "SEX",
    "BIRT",
    "DEAT",
    "BURI",
    "BAPM",
    "OCCU",
    "RESI",
    "EVEN",
    "MARR",
    "DIV",
    "DATE",
    "PLAC",
    "NOTE",
    "CONT",
    "SOUR",
    "PAGE",
    "OBJE",
    "FAMS",
    "FAMC",
    "HUSB",
    "WIFE",
    "CHIL",
]


class Editor(QDialog):
    def __init__(self, parent, i):
        super().__init__(parent)
        self.p = p = parent.p
        self.i = i
        r = p.rs[i]
        self.lines = list(r)
        self.end = next((l.end for l in r if l.end), "\r\n")
        self.resize(880, 650)
        self.setWindowTitle(
            f"{r[0].id}  {r.label()}  ·  " + t("Record editor|Record bewerken")
        )
        box = QVBoxLayout(self)
        box.addWidget(
            QLabel(
                t(
                    "Select a field. Edit its full line or add a child under the selected field.|Kies een veld. Bewerk de hele regel of voeg een subveld toe onder de selectie."
                )
            )
        )
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([t("Field|Veld"), t("Value|Waarde")])
        box.addWidget(self.tree)
        self.tree.setColumnWidth(0, 250)
        fields = row(box)
        fields.addWidget(QLabel(t("Value|Waarde")))
        self.direct = QLineEdit()
        fields.addWidget(self.direct, 1)
        self.direct.textEdited.connect(self.directEdit)
        self.field = QLineEdit()
        box.addWidget(self.field)
        self.tree.currentItemChanged.connect(self.choose)
        self.field.textEdited.connect(self.edit)
        bar = row(box)
        self.tag = combo(bar, tags)
        self.tag.setEditable(True)
        self.value = combo(bar, [""])
        self.value.setEditable(True)
        self.value.setMinimumWidth(210)
        self.tag.currentTextChanged.connect(self.options)
        button(bar, "+ Child field|+ Subveld", self.add)
        button(bar, "Remove branch|Tak verwijderen", self.remove)
        box.addWidget(
            QLabel(
                t(
                    "Family links require editing both records. Validation checks the reverse link.|Pas familiekoppelingen in beide records aan. De controle toetst de terugverwijzing."
                )
            )
        )
        confirm(self, box, self.save)
        self.draw(0)

    def options(self, tag):
        kind = {
            "FAMS": "FAM",
            "FAMC": "FAM",
            "CHIL": "INDI",
            "HUSB": "INDI",
            "WIFE": "INDI",
            "SOUR": "SOUR",
            "OBJE": "OBJE",
        }.get(tag)
        self.value.clear()
        self.value.addItem("")
        if kind:
            from .ordering import ordered
            from .tree import Tree

            for node in ordered(Tree(self.p), kind):
                r = self.p.rs[node.i]
                self.value.addItem(r[0].id + "  " + r.label(), r[0].id)
        elif tag == "SEX":
            self.value.addItems(["M", "F", "U", "X"])

    def draw(self, pos):
        self.tree.clear()
        stack = []
        for n, l in enumerate(self.lines):
            while stack and stack[-1][0] >= l.level:
                stack.pop()
            item = QTreeWidgetItem(
                stack[-1][1] if stack else self.tree,
                [
                    f"{l.level} {l.id} {l.tag}",
                    l.value or (l.body if l.level < 0 else ""),
                ],
            )
            item.setData(0, Qt.UserRole, n)
            stack.append((l.level, item))
            if n == pos:
                self.tree.setCurrentItem(item)
        self.tree.expandAll()

    def choose(self, item, *args):
        if item:
            self.pos = item.data(0, Qt.UserRole)
            l = self.lines[self.pos]
            self.field.setText(l.body)
            self.direct.setText(l.value)
            self.direct.setEnabled(l.level > 0)

    def directEdit(self, v):
        l = self.lines[self.pos]
        body = l.body[: len(l.body) - len(l.value)].rstrip(" ") + (" " + v if v else "")
        self.field.setText(body)
        self.edit(body)

    def edit(self, v):
        self.lines[self.pos] = l = Line(v + self.lines[self.pos].end, 0)
        if self.direct.text() != l.value:
            self.direct.setText(l.value)
        item = self.tree.currentItem()
        item.setText(0, f"{l.level} {l.id} {l.tag}")
        item.setText(1, l.value)

    def after(self):
        n = self.pos + 1
        while n < len(self.lines) and self.lines[n].level > self.lines[self.pos].level:
            n += 1
        return n

    def add(self):
        n = self.after()
        tag = self.tag.currentText().strip()
        v = self.value.currentText()
        if self.value.currentIndex() >= 0 and v == self.value.itemText(
            self.value.currentIndex()
        ):
            v = self.value.currentData() or v
        if not self.lines[n - 1].end:
            self.lines[n - 1] = Line(self.lines[n - 1].body + self.end, 0)
        self.lines.insert(
            n,
            Line(
                f"{self.lines[self.pos].level + 1} {tag}"
                + (" " + v if v else "")
                + self.end,
                0,
            ),
        )
        self.draw(n)
        self.value.setEditText("")

    def remove(self):
        if (
            self.pos
            and QMessageBox.question(
                self,
                "GeneaCheck",
                t(
                    "Delete selected field and descendants?|Gekozen veld en alle subvelden verwijderen?"
                ),
            )
            == QMessageBox.Yes
        ):
            n = self.pos
            del self.lines[n : self.after()]
            self.draw(n - 1)

    def save(self):
        s = replace(self.p.rs, self.i, "".join(l.raw for l in self.lines))
        if s != self.p.s:
            if len(parse(s)) != len(self.p.rs):
                raise ValueError("Record boundary / Recordgrens")
            self.p.change(self.lines[0].body, s)
        self.accept()
