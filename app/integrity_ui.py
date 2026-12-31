"""Read-only view of the current revision. Never resolve a historical address."""
import json
from pathlib import Path

from PySide6.QtWidgets import (QDialog, QFileDialog, QHBoxLayout, QLabel,
                               QMessageBox, QPushButton, QTableWidget,
                               QTableWidgetItem, QVBoxLayout)
from html import escape as escape_tooltip
from . import local_files
from .i18n import translate as t
from .identity import diagnostics


LABELS = {
    "title": "integrity.title",
    "revision": "integrity.revision",
    "empty": "integrity.empty",
    "certainty": "integrity.certainty",
    "reason": "integrity.reason",
    "ref": "integrity.ref",
    "confirmed": "integrity.confirmed",
    "suspected": "integrity.suspected",
    "history": "integrity.history",
    "reused_id": "integrity.reused_id",
    "unverified_discovery": "integrity.unverified_discovery",
    "missing_source": "integrity.missing_source",
    "missing_link": "integrity.missing_link",
    "detached_history": "integrity.detached_history",
    "invalid_pointer": "integrity.invalid_pointer",
    "binding_mismatch": "integrity.binding_mismatch",
    "ambiguous_reference": "integrity.ambiguous_reference",
    "legacy_target_changed": "integrity.legacy_target_changed",
    "legacy_unverified": "integrity.legacy_unverified",
    "key": "integrity.key",
    "id": "integrity.id",
    "index": "integrity.index",
    "address": "integrity.address",
    "compare_revision": "integrity.compare_revision",
    "tasks": "integrity.tasks",
    "documents": "integrity.documents",
    "evidence": "integrity.evidence",
    "note": "integrity.note",
    "prev": "integrity.prev",
    "next": "integrity.next",
    "open": "integrity.open",
    "save": "integrity.save",
    "close": "integrity.close",
    "error": "integrity.error",
    "failed": "integrity.failed",
}


def label(key):
    return t(LABELS[key])


def export(path, revision, rows):
    path = local_files.local(path)
    if path.suffix.lower() != ".json":
        raise ValueError
    data = json.dumps(dict(revision=revision, findings=rows), indent=2)
    with path.open("x", encoding="utf-8") as stream:
        stream.write(data)


def navigate(window, row):
    group = row.get("group")
    if group in ("documents", "tasks", "evidence"):
        window.sectionMode = group
        page = 9 if group == "documents" else 10
        if window.nav.currentRow() == page:
            window.refresh()
        else:
            window.nav.setCurrentRow(page)
        library = window.library
        library.table.clearSelection()
        library.table.setCurrentCell(-1, -1)
        for i, item in enumerate(library.rows):
            if item[0] == row["key"]:
                library.table.selectRow(i)
                break
    elif "index" in row:
        window.nav.setCurrentRow(12)


class Integrity(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.revision = window.p.head
        self.rows = list(diagnostics(window.p))
        self.setWindowTitle(label("title"))
        self.resize(880, 425)
        box = QVBoxLayout(self)
        box.addWidget(QLabel(label("revision") + f" {self.revision}   ·   " +
                             (str(len(self.rows)) if self.rows else label("empty"))))
        table = self.table = QTableWidget(len(self.rows), 3)
        table.setHorizontalHeaderLabels([label(k) for k in ("certainty", "reason", "ref")])
        table.setSelectionBehavior(table.SelectionBehavior.SelectRows)
        table.setSelectionMode(table.SelectionMode.SingleSelection)
        table.setEditTriggers(table.EditTrigger.NoEditTriggers)
        for i, row in enumerate(self.rows):
            ref = " · ".join(f"{label(k)} {v}" for k, v in row.items()
                             if k not in ("reason", "certainty", "group"))
            if "group" in row:
                ref = label(row["group"]) + " · " + ref
            for j, value in enumerate((label(row["certainty"]), label(row["reason"]), ref)):
                item = QTableWidgetItem(value)
                item.setToolTip(escape_tooltip(value))
                table.setItem(i, j, item)
        # Account for the Studio theme's cell padding before the first paint.
        metrics = table.fontMetrics()
        for column in range(3):
            width = max([metrics.horizontalAdvance(table.horizontalHeaderItem(column).text())]
                        + [metrics.horizontalAdvance(table.item(i, column).text())
                           for i in range(len(self.rows))])
            table.setColumnWidth(column, max((132, 258, 380)[column], width + 40))
        table.verticalHeader().setDefaultSectionSize(metrics.height() + 22)
        table.setHorizontalScrollMode(table.ScrollMode.ScrollPerPixel)
        table.horizontalHeader().setStretchLastSection(True)
        box.addWidget(table)
        note = QLabel(label("note"))
        note.setWordWrap(True)
        box.addWidget(note)
        bar = QHBoxLayout()
        box.addLayout(bar)
        for name, action in (("prev", lambda: table.selectRow(table.currentRow()-1)),
                             ("next", lambda: table.selectRow(table.currentRow()+1)),
                             ("open", self.accept), ("save", self.save), ("close", self.reject)):
            button = QPushButton(label(name))
            button.clicked.connect(action)
            button.setAutoDefault(False)
            bar.addWidget(button)
            setattr(self, name + "_button", button)
        table.itemSelectionChanged.connect(self.update_buttons)
        table.selectRow(0)
        self.update_buttons()

    def update_buttons(self):
        i = self.table.currentRow()
        self.prev_button.setEnabled(i > 0)
        self.next_button.setEnabled(0 <= i < len(self.rows)-1)
        self.open_button.setEnabled(i >= 0 and bool({"group", "index"} & self.rows[i].keys()))

    def save(self):
        path, _ = QFileDialog.getSaveFileName(self, label("save"), "integrity.json", "JSON (*.json)")
        if path:
            try:
                export(path, self.revision, self.rows)
            except (OSError, ValueError):
                QMessageBox.warning(self, self.windowTitle(), label("error"))


def run(window):
    try:
        dialog = Integrity(window)
    except Exception:
        QMessageBox.warning(window, label("title"), label("failed"))
        return
    if dialog.exec() and window.p.head == dialog.revision:
        navigate(window, dialog.rows[dialog.table.currentRow()])
    dialog.deleteLater()
