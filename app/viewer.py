from .forms import *
from .graph import Canvas
from .archive import *
from PySide6.QtGui import QPixmap, QImage, QTransform, QKeySequence, QShortcut
import pypdfium2 as pdfium


def text_file(path):
    raw = Path(path).read_bytes()
    return raw.decode(
        "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    )


class Viewer(QDialog):
    def __init__(self, parent, p, key):
        super().__init__(parent)
        self.p = p
        self.key = key
        self.doc = workspace(p.marks)["documents"][key]
        path = document_path(p, self.doc)
        ext = path.suffix.lower()
        self.setWindowTitle(self.doc["title"])
        self.resize(1260, 790)
        box = QVBoxLayout(self)
        box.setContentsMargins(18, 12, 18, 16)
        top = row(box)
        heading(top, self.windowTitle()).setWordWrap(False)
        top.addStretch()
        from . import assistant
        button(top,"AI Research|AI-onderzoek",lambda:assistant.run(self,lambda:assistant.launch(self.window_owner(),doc=self)))
        button(top, "Full screen|Volledig scherm", self.full)
        QShortcut(QKeySequence("F11"), self, activated=self.full)
        self.split = QSplitter()
        box.addWidget(self.split, 1)
        left = QWidget()
        self.split.addWidget(left)
        area = QVBoxLayout(left)
        area.setContentsMargins(0, 0, 8, 0)
        self.pdf = None
        if ext in (".md", ".markdown", ".txt"):
            data = QPlainTextEdit()
            data.setReadOnly(True)
            data.setPlainText(text_file(path))
            area.addWidget(data)
        else:
            bar = row(area)
            self.view = Canvas()
            self.scene = QGraphicsScene(self.view)
            self.view.setScene(self.scene)
            self.view.setDragMode(QGraphicsView.ScrollHandDrag)
            area.addWidget(self.view, 1)
            if ext == ".pdf":
                self.pdf = pdfium.PdfDocument(str(path))
                self.page = QSpinBox()
                self.page.setRange(1, len(self.pdf))
                button(bar, "‹", self.pageBack)
                bar.addWidget(self.page)
                label(bar, " / " + str(len(self.pdf)))
                button(bar, "›", self.page.stepUp)
                self.page.valueChanged.connect(self.render)
                button(bar, "Fit width|Breedte", self.widthFit)
            else:
                self.original = QPixmap(str(path))
                if self.original.isNull():
                    raise ValueError("Unreadable image.|Onleesbare afbeelding.")
                self.angle = 0
                button(bar, "Rotate 90°|Draai 90°", self.rotate)
            bar.addStretch()
            button(bar, "−", lambda: self.view.zoom(0.82))
            button(bar, "+", lambda: self.view.zoom(1.22))
            button(bar, "Fit page|Passend", self.view.fit)
            button(bar, "100%", self.view.resetTransform)
            self.render()
        self.right = QWidget()
        self.split.addWidget(self.right)
        self.split.setSizes([800, 400])
        button(
            top,
            "Transcription panel|Transcriptiepaneel",
            lambda: self.right.setVisible(not self.right.isVisible()),
        )
        pane = QVBoxLayout(self.right)
        heading(pane, t("Transcription|Transcriptie"))
        label(
            pane,
            t(
                "Enter the text as written, or import a text file from Scriptum Studio.|Voer tekst in of importeer tekst uit Scriptum Studio."
            ),
        )
        self.trans = QPlainTextEdit()
        self.trans.setPlainText(self.doc.get("transcript", ""))
        pane.addWidget(self.trans, 1)
        button(
            pane, "Import TXT or Markdown|TXT of Markdown importeren", self.importText
        )
        bottom = row(box)
        self.notice = label(bottom, "")
        self.trans.document().modificationChanged.connect(
            lambda dirty: self.notice.setText(t("Unsaved changes|Niet-opgeslagen wijzigingen") if dirty else "")
        )
        bottom.addStretch()
        button(bottom, "Close|Sluiten", self.reject)
        primary(bottom, "Save transcription|Transcriptie opslaan", self.save)

    def window_owner(self):
        owner=self.parent()
        while owner and not hasattr(owner,"nav"):
            owner=owner.parent()
        return owner

    def full(self):
        self.showNormal() if self.isFullScreen() else self.showFullScreen()

    def pageBack(self):
        self.page.stepDown()

    def widthFit(self):
        scale = (self.view.viewport().width() - 12) / max(1, self.scene.width())
        self.view.resetTransform()
        self.view.scale(scale, scale)

    def rotate(self):
        self.angle = (self.angle + 90) % 360
        self.render()

    def render(self, *args):
        if self.pdf is not None:
            pg = self.pdf[self.page.value() - 1]
            try:
                scale = min(2.5, 4400 / max(pg.get_size()))
                bm = pg.render(scale=scale, rev_byteorder=True)
                try:
                    im = QImage(
                        bytes(bm.buffer),
                        bm.width,
                        bm.height,
                        bm.stride,
                        QImage.Format_RGB888,
                    ).copy()
                    pix = QPixmap.fromImage(im)
                finally:
                    bm.close()
            finally:
                pg.close()
        else:
            pix = self.original.transformed(
                QTransform().rotate(self.angle), Qt.SmoothTransformation
            )
        self.scene.clear()
        item = self.scene.addPixmap(pix)
        item.setTransformationMode(Qt.SmoothTransformation)
        self.scene.setSceneRect(item.boundingRect())
        from PySide6.QtCore import QTimer

        QTimer.singleShot(0, self.view, self.view.fit)

    def importText(self):
        file = QFileDialog.getOpenFileName(
            self, t("Import text|Tekst importeren"), "", "Text (*.txt *.md *.markdown)"
        )[0]
        if file:
            data = text_file(file)
            if self.trans.toPlainText():
                self.trans.appendPlainText(data)
            else:
                self.trans.setPlainText(data)

    def save(self):
        update(
            self.p,
            "documents",
            self.key,
            {"transcript": self.trans.toPlainText()},
            t("Transcription|Transcriptie") + " · " + self.windowTitle(),
        )
        self.trans.document().setModified(False)
        self.notice.setText(t("Saved to project|Opgeslagen in project"))

    def reject(self):
        if (
            self.trans.document().isModified()
            and QMessageBox.question(
                self,
                "GeneaCheck",
                t("Discard unsaved text?|Niet-opgeslagen tekst negeren?"),
            )
            != QMessageBox.Yes
        ):
            return
        if self.pdf is not None:
            self.pdf.close()
            self.pdf = None
        super().reject()
