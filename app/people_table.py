"""Render large People lists without allocating widgets for off-screen cells."""
from html import escape
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtWidgets import QHeaderView, QTableView

from .names import NameDelegate
from .ordering import parts
from .widgets import t


class PeopleModel(QAbstractTableModel):
    headings = ("assistant.name", "assistant.birth", "assistant.death", "discoveries.occupation")

    def __init__(self, tree, parent):
        super().__init__(parent)
        self.tree = tree
        self.rows = []

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.headings)

    def headerData(self, section, orientation, role):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return t(self.headings[section])

    def data(self, index, role):
        if not index.isValid():
            return None
        key, values = self.rows[index.row()]
        if role == Qt.DisplayRole:
            return values[index.column()]
        if role == Qt.ToolTipRole:
            return escape(values[index.column()])
        if role == Qt.UserRole + 1 and index.column() == 0:
            return [parts(self.tree.roots[key].get("NAME"))[0]]


class PeopleTable(QTableView):
    def __init__(self, tree):
        super().__init__()
        self.setModel(PeopleModel(tree, self))
        self.setItemDelegateForColumn(0, NameDelegate(self))
        self.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.verticalHeader().setDefaultSectionSize(48)

    def display(self, rows):
        model = self.model()
        model.beginResetModel()
        model.rows = rows
        model.endResetModel()
        if rows:
            self.selectRow(0)

    def currentRow(self):
        return self.currentIndex().row()
