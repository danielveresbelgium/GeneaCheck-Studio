from PySide6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem, QStyle
from PySide6.QtGui import QFont, QFontMetrics, QPalette
from PySide6.QtCore import Qt


class NameDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        text, opt.text = opt.text, ""
        style = opt.widget.style()
        style.drawControl(QStyle.CE_ItemViewItem, opt, painter, opt.widget)
        rect = opt.rect.adjusted(8, 0, -6, 0)
        painter.save()
        painter.setClipRect(rect)
        painter.setPen(
            opt.palette.color(
                QPalette.HighlightedText
                if opt.state & QStyle.State_Selected
                else QPalette.Text
            )
        )
        surnames = index.data(Qt.UserRole + 1) or []
        for i, part in enumerate(text.split(" & ")):
            surname = (
                surnames[i]
                if i < len(surnames) and part.startswith(surnames[i])
                else ""
            )
            for segment, bold in [
                (" & " if i else "", False),
                (surname, True),
                (part[len(surname) :], False),
            ]:
                font = QFont(opt.font)
                font.setBold(bold)
                painter.setFont(font)
                fm = QFontMetrics(font)
                painter.drawText(
                    rect,
                    Qt.AlignVCenter | Qt.AlignLeft,
                    fm.elidedText(segment, Qt.ElideRight, rect.width()),
                )
                rect.setLeft(rect.left() + fm.horizontalAdvance(segment))
        painter.restore()
