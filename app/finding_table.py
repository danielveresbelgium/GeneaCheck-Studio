"""Virtual findings and duplicate review. Keep row keys identical to export selections."""
from html import escape
from PySide6.QtCore import QAbstractTableModel, QModelIndex, Qt
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHeaderView, QTableView, QStyledItemDelegate, QStyleOptionButton, QStyle
from .widgets import t


class Action(QStyledItemDelegate):
    def paint(self, painter, option, index):
        button = QStyleOptionButton()
        button.rect = option.rect.adjusted(4, 6, -4, -6)
        button.text = index.data()
        button.palette = option.palette
        button.state = QStyle.State_Enabled
        if option.state & QStyle.State_MouseOver:
            button.state |= QStyle.State_MouseOver
        option.widget.style().drawControl(QStyle.CE_PushButton, button, painter, option.widget)


class Findings(QAbstractTableModel):
    headings = ("tables.severity", "ui.issue_people", "ui.explanation_dates", "Status", "ui.action")

    def __init__(self, parent, page, dark):
        super().__init__(parent)
        self.rows = []
        self.action = t("ui.review_issue" if page == 3 else "ui.compare")
        self.colors = (("#ff9892", "#ffc980", "#8cc8ff", "#62decd") if dark else
                       ("#b43339", "#995700", "#245ea4", "#087567"))

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self.headings)

    def headerData(self, section, orientation, role):
        if role == Qt.DisplayRole and orientation == Qt.Horizontal:
            return t(self.headings[section])

    def data(self, index, role):
        if not index.isValid():
            return None
        (item, _), values = self.rows[index.row()]
        col = index.column()
        if role == Qt.ForegroundRole and col == 0:
            return QColor(self.colors[item[0]])
        if role in (Qt.DisplayRole, Qt.ToolTipRole):
            text = self.action if col == 4 else values[col]
            return escape(text) if role == Qt.ToolTipRole else text


class FindingTable(QTableView):
    def __init__(self, page, dark, edit):
        super().__init__()
        self.setModel(Findings(self, page, dark))
        self.setItemDelegateForColumn(4, Action(self))
        self.clicked.connect(lambda index: edit(index.row()) if index.column() == 4 else None)
        header = self.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.Stretch)
        for column, width in ((0, 126), (1, 215), (3, 122), (4, 148)):
            header.setSectionResizeMode(column, QHeaderView.Fixed)
            self.setColumnWidth(column, width)
        self.verticalHeader().setDefaultSectionSize(92)

    def display(self, rows):
        model = self.model()
        model.beginResetModel()
        model.rows = rows
        model.endResetModel()
        if rows:
            self.selectRow(0)

    def currentRow(self):
        return self.currentIndex().row()
