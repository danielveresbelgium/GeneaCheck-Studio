"""Exercise the real Qt dialogs on disposable projects in source and packaged checks."""
import csv
import json
from pathlib import Path
from xml.etree import ElementTree

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QFileDialog, QLineEdit, QMessageBox, QPushButton

from .ui import ExportDialog, Project, t


def drive(action, destination=None):
    seen = []
    timer = QTimer()
    def respond():
        modal = QApplication.activeModalWidget()
        if isinstance(modal, QMessageBox):
            seen.append(modal.text())
            (modal.button(QMessageBox.Yes) or modal.button(QMessageBox.Ok)).click()
        elif isinstance(modal, QFileDialog):
            seen.append("chooser")
            if destination is None or seen.count("chooser") > 1:
                modal.reject()
            else:
                modal.setDirectory(str(destination.parent))
                modal.findChild(QLineEdit, "fileNameEdit").setText(destination.name)
                modal.accept()
    timer.timeout.connect(respond)
    timer.start(40)
    try:
        action()
    finally:
        timer.stop()
    assert seen.count("chooser") == 1, seen
    return seen


def validate(path):
    import pypdfium2
    from docx import Document
    from openpyxl import load_workbook
    from PySide6.QtGui import QImage
    from .core import parse, decode

    ext = path.suffix
    raw = path.read_bytes()
    assert raw
    if ext == ".pdf":
        doc = pypdfium2.PdfDocument(raw)
        assert len(doc)
        doc.close()
    elif ext == ".docx":
        assert Document(path).paragraphs
    elif ext == ".xlsx":
        book = load_workbook(path)
        assert book.sheetnames
        book.close()
    elif ext == ".png":
        assert not QImage(str(path)).isNull()
    elif ext == ".svg":
        assert ElementTree.fromstring(raw).tag.endswith("svg")
    elif ext == ".ged":
        assert parse(decode(raw)[0])
    elif ext == ".json":
        assert json.loads(raw)
    elif ext == ".html":
        from html.parser import HTMLParser
        parser = HTMLParser()
        parser.feed(raw.decode())
        parser.close()
        assert b"</html>" in raw.lower()
    elif ext == ".csv":
        assert len(next(csv.reader(raw.decode("utf-8-sig").splitlines()))) > 1
    elif ext == ".md":
        assert raw.startswith(b"# ") and b"---" in raw


def exercise(window, directory):
    app = QApplication.instance()
    flag = Qt.ApplicationAttribute.AA_DontUseNativeDialogs
    previous = app.testAttribute(flag)
    app.setAttribute(flag, True)
    try:
        directory = Path(directory) / "New folder"
        directory.mkdir()
        original = window.p.path
        before = original.read_bytes()
        window.saveButton.click()
        assert window.statusBar().currentMessage()
        drive(window.saveAsButton.click)
        assert window.p.path == original
        drive(window.saveAsButton.click, directory / "Independent")
        p = window.p
        assert p.path == directory / "Independent.gcs"
        assert original.read_bytes() == before
        snapshot = p.path.read_bytes()
        for kind, formats in [
            ("history", "pdf docx"), ("workbook", "xlsx"), ("website", "html"),
            ("chart", "png svg"), ("data", "ged json"), ("validation", "csv md"),
        ]:
            for fmt in formats.split():
                d = ExportDialog(window)
                d.show()
                app.processEvents()
                d.kind.setCurrentIndex(d.kind.findData(kind))
                d.fmt.setCurrentText(fmt.upper())
                next(b for b in d.findChildren(QPushButton)
                     if b.text() == t("Refresh preview|Voorbeeld vernieuwen")).click()
                assert d.ready, (fmt, d.msg.toPlainText())
                dest = directory / ("Report-" + fmt)
                file = dest.with_suffix("." + fmt)
                drive(d.writeButton.click)
                assert d.isVisible() and not file.exists()
                file.write_bytes(b"protected")
                messages = drive(d.writeButton.click, dest)
                assert d.isVisible() and file.read_bytes() == b"protected", messages
                assert messages[-1].startswith(("File already exists", "Bestand bestaat")), messages
                file.unlink()
                messages = drive(d.writeButton.click, dest)
                assert d.result() and file.is_file(), (fmt, messages)
                validate(file)
                assert p.path.read_bytes() == snapshot
                d.deleteLater()
        window.select(Project(p.path))
        window.p.save()
    finally:
        app.setAttribute(flag, previous)

