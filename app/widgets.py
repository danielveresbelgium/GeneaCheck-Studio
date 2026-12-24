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
    from . import i18n
    return i18n.translate(s, "nl" if nl else i18n.current if i18n.current != "nl" else "en")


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
    b.button(QDialogButtonBox.Save).setText(t('widgets.save'))
    b.button(QDialogButtonBox.Cancel).setText(t('assistant.cancel'))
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


FIELD_LABELS = {
    "HUSB": "edit.HUSB",
    "WIFE": "edit.WIFE",
    "CHIL": "edit.CHIL",
    "FAMC": "edit.FAMC",
    "FAMS": "edit.FAMS",
    "BIRT": "edit.BIRT",
    "DEAT": "edit.DEAT",
    "CHAN": "edit.CHAN",
    "CREA": "edit.CREA",
    "MARR": "edit.MARR",
    "DIV": "edit.DIV",
    "INDI": "edit.INDI",
    "FAM": "edit.FAM",
    "NAME": "edit.NAME",
    "SEX": "edit.SEX",
    "SOUR": "edit.SOUR",
    "OBJE": "edit.OBJE",
    "NOTE": "edit.NOTE",
    "BURI": "edit.BURI",
    "BAPM": "edit.BAPM",
    "OCCU": "edit.OCCU",
    "RESI": "edit.RESI",
    "EVEN": "edit.EVEN",
    "DATE": "edit.DATE",
    "TIME": "edit.TIME",
    "PLAC": "edit.PLAC",
    "CONT": "edit.CONT",
    "PAGE": "edit.PAGE",
    "PEDI": "edit.PEDI",
    "TITL": "edit.TITL",
    "HEAD": "edit.HEAD",
    "TRLR": "edit.TRLR",
    "GIVN": "edit.GIVN",
    "SURN": "edit.SURN",
}


class Editor(QDialog):
    def __init__(self, parent, i):
        super().__init__(parent)
        self.p = p = parent.p
        self.i = i
        r = p.rs[i]
        self.lines = list(r)
        self.line_index = 0
        self.end = next((l.end for l in r if l.end), "\r\n")
        from .tree import Tree
        from .presentation import name
        self.records = Tree(p)
        self.resize(980, 710)
        title = name(self.records, self.records.roots[i]) + "   " + r[0].id
        self.setWindowTitle(title + " · " + t("widgets.record_editor"))
        box = QVBoxLayout(self)
        header = QLabel()
        header.setTextFormat(Qt.PlainText)
        header.setText(title)
        header.setStyleSheet("font-size:20px;font-weight:600;padding:6px")
        box.addWidget(header)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([t('tables.field'), t('assistant.value')])
        box.addWidget(self.tree)
        self.tree.setColumnWidth(0, 340)
        self.tree.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tree.setStyleSheet("QTreeWidget::item{padding:4px} QTreeWidget::item:selected{background:#087868;color:white}")
        self.info = QLabel()
        self.info.setTextFormat(Qt.PlainText)
        self.info.setWordWrap(True)
        box.addWidget(self.info)
        fields = row(box)
        fields.addWidget(QLabel(t('edit.value')))
        self.direct = QLineEdit()
        fields.addWidget(self.direct, 1)
        self.direct.textEdited.connect(self.directEdit)
        self.pick = combo(fields, [])
        self.pick.activated.connect(self.selectReference)
        box.addWidget(QLabel(t("edit.raw")))
        self.field = QLineEdit()
        box.addWidget(self.field)
        self.tree.currentItemChanged.connect(self.choose)
        self.field.textEdited.connect(self.edit)
        box.addWidget(QLabel(t("edit.child")))
        bar = row(box)
        self.tag = combo(bar, tags + ["CHAN", "TIME"])
        self.tag.setEditable(True)
        for j in range(self.tag.count()):
            self.tag.setItemData(j, self.caption(self.tag.itemText(j)), Qt.ToolTipRole)
        self.value = combo(bar, [""])
        self.value.setEditable(True)
        self.value.setMinimumWidth(210)
        self.tag.currentTextChanged.connect(self.options)
        self.addButton = button(bar, "edit.add", self.add)
        self.removeButton = button(bar, "edit.remove", self.remove)
        self.value.currentTextChanged.connect(self.controls)
        self.tag.currentTextChanged.connect(self.controls)
        confirm(self, box, self.save)
        self.tag.setCurrentText("NOTE")
        self.draw(0)

    def selectReference(self, index):
        if self.pick.currentData():
            self.direct.setText(self.pick.currentData())
            self.directEdit(self.direct.text())

    def caption(self, tag):
        key = FIELD_LABELS.get(tag)
        return tag if not key else tag + " — " + t(key)

    def readable(self, value):
        from .presentation import name
        node = self.records.find(value)
        return name(self.records, node) + " (" + value + ")" if node else value

    def controls(self, *_):
        from .record_edit import LINKS, ROLES
        line = self.lines[self.line_index]
        tag = self.tag.currentText().strip()
        valid = line.level >= 0 and bool(tag) and self.lines[0].tag != "TRLR"
        if tag in ("SEX", "BIRT", "DEAT", "BURI", "BAPM", "OCCU"):
            valid &= line.level == 0 and line.tag == "INDI"
        if tag == "CHAN":
            valid &= line.level == 0 and line.tag != "HEAD"
        if tag == "TIME":
            valid &= line.tag == "DATE"
        if tag == "DATE":
            valid &= line.level > 0 or line.tag == "HEAD"
        if tag == "NAME" and line.level == 0:
            valid &= line.tag in ("INDI", "SUBM", "REPO")
        if tag in ("MARR", "DIV"):
            valid &= line.level == 0 and line.tag == "FAM"
        if tag in LINKS + ROLES:
            valid &= (line.level == 0 and line.tag == ("FAM" if tag in ROLES else "INDI")
                      and bool(self.value.currentText()))
        if tag in ("HUSB", "WIFE", "SEX", "CHAN"):
            valid &= not any(l.level == 1 and l.tag == tag for l in self.lines)
        self.addButton.setEnabled(valid)
        self.removeButton.setEnabled(self.line_index > 0 and not (
            self.lines[0].tag == "HEAD" and line.tag in ("GEDC", "VERS", "CHAR")
        ))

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
                self.value.addItem(self.readable(r[0].id), r[0].id)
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
                    f"{l.level}  {self.caption(l.tag)}  {l.id}",
                    self.readable(l.value) or (l.body if l.level < 0 else ""),
                ],
            )
            item.setData(0, Qt.UserRole, n)
            stack.append((l.level, item))
            if n == pos:
                self.tree.setCurrentItem(item)
        self.tree.expandAll()

    def choose(self, item, *args):
        if item:
            self.line_index = item.data(0, Qt.UserRole)
            l = self.lines[self.line_index]
            self.field.setText(l.body)
            self.direct.setText(l.value)
            self.direct.setEnabled(l.level > 0)
            self.field.setEnabled(self.line_index > 0 or l.tag not in ("INDI", "FAM", "HEAD", "TRLR"))
            if not self.line_index:
                self.direct.setEnabled(self.field.isEnabled())
            self.describe(l)

    def describe(self, l):
        from .record_edit import LINKS, ROLES
        kind = "INDI" if l.tag in ROLES else "FAM" if l.tag in LINKS else ""
        hint = "edit.detail"
        if not self.line_index:
            hint = "edit.root"
        elif kind:
            hint = "edit.hint"
        elif l.tag == "CHAN":
            hint = "edit.stamp"
        elif l.tag in ("BIRT", "MARR", "DEAT", "DIV"):
            hint = "edit.event"
        self.info.setText(t("edit.selected") + "   ·   " + self.caption(l.tag) + "\n" + t(hint))
        self.pick.setVisible(bool(kind) and bool(self.line_index))
        if self.pick.property("kind") != kind:
            self.pick.clear()
            self.pick.setProperty("kind", kind)
            if kind:
                for r in self.records.kind(kind):
                    self.pick.addItem(self.readable(r.id), r.id)
        self.pick.setCurrentIndex(self.pick.findData(l.value))
        self.controls()

    def directEdit(self, v):
        l = self.lines[self.line_index]
        body = l.body[: len(l.body) - len(l.value)].rstrip(" ") + (" " + v if v else "")
        self.field.setText(body)
        self.edit(body)

    def edit(self, v):
        self.lines[self.line_index] = l = Line(v + self.lines[self.line_index].end, 0)
        if self.direct.text() != l.value:
            self.direct.setText(l.value)
        item = self.tree.currentItem()
        item.setText(0, f"{l.level}  {self.caption(l.tag)}  {l.id}")
        item.setText(1, self.readable(l.value))
        self.describe(l)

    def after(self):
        n = self.line_index + 1
        while n < len(self.lines) and self.lines[n].level > self.lines[self.line_index].level:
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
                f"{self.lines[self.line_index].level + 1} {tag}"
                + (" " + v if v else "")
                + self.end,
                0,
            ),
        )
        self.draw(n)
        self.value.setEditText("")

    def remove(self):
        if (
            self.line_index
            and QMessageBox.question(
                self,
                "GeneaCheck",
                t(
                    'widgets.delete_selected_field_and_descendants'
                ),
            )
            == QMessageBox.Yes
        ):
            n = self.line_index
            del self.lines[n : self.after()]
            self.draw(n - 1)

    def reject(self):
        if "".join(l.raw for l in self.lines) != self.p.rs[self.i].raw():
            if QMessageBox.question(self, self.windowTitle(), t("edit.discard"),
                                    QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
                return
        super().reject()

    def save(self):
        from .record_edit import edited
        def role(f):
            value, ok = QInputDialog.getItem(self, self.readable(f.id), t("edit.role"),
                                             [self.caption(k) for k in ("HUSB","WIFE")], 0, False)
            if not ok:
                raise ValueError(t("edit.role"))
            return value.split()[0]
        try:
            text = edited(self.p, self.i, self.lines, role)
            if text != self.p.s:
                self.p.change(self.lines[0].body, text)
        except (ValueError, OSError) as exc:
            QMessageBox.warning(self, self.windowTitle(), t(str(exc)))
            return
        self.accept()


def delete_family(w, fid):
    from .record_edit import deletion, ROLES
    from .presentation import name
    from .tree import Tree
    try:
        text, marks, details = deletion(w.p, fid)
        tree = Tree(w.p)
        names = [name(tree, tree.find(n.value)) + " " + n.value
                 for n in tree.find(fid).kids if n.tag in ROLES]
        dlg = QMessageBox(QMessageBox.Warning, t("edit.delete"), "", QMessageBox.Yes | QMessageBox.No, w)
        dlg.setTextFormat(Qt.PlainText)
        dlg.setText(fid + "\n" + "\n".join(names) + "\n\n" + t("edit.warning"))
        dlg.setDetailedText(details)
        dlg.setDefaultButton(QMessageBox.No)
        if dlg.exec() == QMessageBox.Yes:
            w.p.change(t("edit.delete") + " " + fid, text, marks, critical="delete")
            w.refresh()
    except (ValueError, OSError) as exc:
        QMessageBox.warning(w, t("edit.delete"), t(str(exc)))
