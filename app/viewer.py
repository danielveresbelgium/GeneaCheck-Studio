from .forms import *
from .graph import Canvas
from .archive import *
from PySide6.QtGui import QPixmap, QImage, QTransform, QKeySequence, QShortcut
import pypdfium2 as pdfium


def confirm_network(parent, path):
    prompt = QMessageBox(parent)
    prompt.setIcon(QMessageBox.Warning)
    prompt.setWindowTitle(t("nav.documents"))
    prompt.setTextFormat(Qt.PlainText)
    prompt.setText(t("files.network"))
    prompt.setInformativeText(path)
    prompt.setStandardButtons(QMessageBox.Yes | QMessageBox.No)
    prompt.setDefaultButton(QMessageBox.No)
    prompt.setEscapeButton(QMessageBox.No)
    return prompt.exec() == QMessageBox.Yes


def _raster(path):
    # Use the approved file only. Do not let Qt search for adjacent variants
    # or autodetect a different format with embedded resource references.
    from PySide6.QtCore import QFile, QIODevice
    from PySide6.QtGui import QImageReader
    fmt = path.suffix[1:].lower()
    fmt = {"jpg": "jpeg", "tif": "tiff"}.get(fmt, fmt)
    if fmt not in ("jpeg", "png", "webp", "tiff"):
        raise ValueError("viewer.unreadable_image")
    stream = QFile(str(path))
    if not stream.open(QIODevice.ReadOnly):
        raise ValueError("viewer.unreadable_image")
    try:
        reader = QImageReader(stream, fmt.encode("ascii"))
        reader.setAutoDetectImageFormat(False)
        return reader.read()
    finally:
        stream.close()


def text_file(path):
    return _read_text(local_files.local(path))


def _read_text(path):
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
        path = document_path(p, self.doc, confirm=lambda target: confirm_network(parent, target))
        ext = path.suffix.lower()
        self.setWindowTitle(self.doc["title"])
        self.resize(1260, 790)
        box = QVBoxLayout(self)
        box.setContentsMargins(18, 12, 18, 16)
        top = row(box)
        heading(top, self.windowTitle()).setWordWrap(False)
        top.addStretch()
        from . import assistant
        button(top,'nav.ai_research',lambda:assistant.run(self,lambda:assistant.launch(self.window_owner(),doc=self)))
        button(top, 'viewer.full_screen', self.full)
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
            data.setPlainText(_read_text(path))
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
                button(bar, 'viewer.fit_width', self.widthFit)
            else:
                self.original = QPixmap.fromImage(_raster(path))
                if self.original.isNull():
                    raise ValueError('viewer.unreadable_image')
                self.angle = 0
                button(bar, 'viewer.rotate_90', self.rotate)
            bar.addStretch()
            button(bar, "−", lambda: self.view.zoom(0.82))
            button(bar, "+", lambda: self.view.zoom(1.22))
            button(bar, 'viewer.fit_page', self.view.fit)
            button(bar, "100%", self.view.resetTransform)
            self.render()
        self.right = QWidget()
        self.split.addWidget(self.right)
        self.split.setSizes([800, 400])
        button(
            top,
            'viewer.transcription_panel',
            lambda: self.right.setVisible(not self.right.isVisible()),
        )
        pane = QVBoxLayout(self.right)
        heading(pane, t('library.transcription'))
        label(
            pane,
            t(
                'viewer.enter_the_text_as_written_or_import'
            ),
        )
        self.trans = QPlainTextEdit()
        self.trans.setPlainText(self.doc.get("transcript", ""))
        pane.addWidget(self.trans, 1)
        button(
            pane, 'viewer.import_txt_or_markdown', self.importText
        )
        bottom = row(box)
        self.notice = label(bottom, "")
        self.trans.document().modificationChanged.connect(
            lambda dirty: self.notice.setText(t('viewer.unsaved_changes') if dirty else "")
        )
        bottom.addStretch()
        button(bottom, 'assistant.close', self.reject)
        primary(bottom, 'viewer.save_transcription', self.save)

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
            self, t('viewer.import_text'), "", "Text (*.txt *.md *.markdown)"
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
            t('library.transcription') + " · " + self.windowTitle(),
        )
        self.trans.document().setModified(False)
        self.notice.setText(t('viewer.saved_to_project'))

    def reject(self):
        if (
            self.trans.document().isModified()
            and QMessageBox.question(
                self,
                "GeneaCheck",
                t('viewer.discard_unsaved_text'),
            )
            != QMessageBox.Yes
        ):
            return
        if self.pdf is not None:
            self.pdf.close()
            self.pdf = None
        super().reject()
