import sys

from app.ui import (
    Project,
    QApplication,
    QMessageBox,
    Window,
    t,
    Form,
    Comparison,
    ExportDialog,
)


def error(kind, value, tb):
    message = str(value) or kind.__name__
    if isinstance(value, FileExistsError):
        message = t(
            "This name is already in use. Choose a new file name.|Deze naam is al in gebruik. Kies een nieuwe bestandsnaam."
        )
    if isinstance(value, UnicodeError):
        message = t(
            "The file encoding cannot represent this text. Check the original file and the characters you entered.|Controleer de tekencodering en ingevoerde tekens."
        )
    QMessageBox.critical(None, "GeneaCheck Studio", message)


def smoke(window):
    from tempfile import TemporaryDirectory
    from pathlib import Path

    with TemporaryDirectory() as temp:
        p = Project(Path(temp) / "sample.gcs", window.examplePath())
        try:
            window.select(p)
            from app import assistant, ai
            if ai.protect(ai.protect("sample"), True) != "sample":
                raise RuntimeError("Credential protection")
            for mode in (True,False):
                settings = assistant.Manager(window,mode)
                settings.show()
                QApplication.processEvents()
                settings.reject()
            for j in range(13):
                window.nav.setCurrentRow(j)
                QApplication.processEvents()
            for cls, kind in [
                (Form, "Parent born"),
                (Comparison, "Possible duplicate"),
            ]:
                item = next(r for r in p.results if r[2].startswith(kind))
                d = cls(window, item[1], item)
                d.show()
                QApplication.processEvents()
                if d.draft() != p.s:
                    raise RuntimeError("Preview")
                if cls == Comparison:
                    from app.wizard import Wizard
                    from app.presentation import related

                    wizard = Wizard(d, related(d.tree, item))
                    wizard.show()
                    wizard.advance()
                    wizard.keep.setCurrentIndex(1)
                    for c, _ in wizard.fields.values():
                        c.setCurrentIndex(1)
                    wizard.advance()
                    if wizard.step != 2 or p.head != 1:
                        raise RuntimeError("Preview")
                    wizard.reject()
                d.close()
            from app.archive import save_document, save_source, save_citation, update
            from app.viewer import Viewer
            from PySide6.QtGui import QPdfWriter, QPainter, QImage

            source = save_source(
                p, "", {"TITL": "Test register", "REPO": "Test archive"}
            )
            save_citation(p, source, "@A@/BIRT:1", {"PAGE": "23"})
            path = Path(temp) / "sample.pdf"
            writer = QPdfWriter(str(path))
            pen = QPainter(writer)
            pen.drawText(100, 100, "Sample")
            writer.newPage()
            pen.drawText(100, 100, "Second")
            pen.end()
            del writer
            for ext in ("pdf", "tiff", "webp", "jpg", "png"):
                doc = path.with_suffix("." + ext)
                if ext != "pdf":
                    image = QImage(100, 80, QImage.Format_RGB32)
                    image.fill(0xFFFFFFFF)
                    if not image.save(str(doc)):
                        raise RuntimeError("Image format")
                key = save_document(p, "", {"title": "sample"}, doc, True)
                viewer = Viewer(window, p, key)
                viewer.show()
                QApplication.processEvents()
                if ext == "pdf":
                    viewer.page.stepUp()
                    if viewer.page.value() != 2:
                        raise RuntimeError("PDF")
                else:
                    viewer.rotate()
                viewer.trans.setPlainText("Trial")
                viewer.save()
                viewer.reject()
            update(
                p, "tasks", "", {"title": "Check", "status": 0, "priority": 1}, "Trial"
            )
            window.nav.setCurrentRow(9)
            window.nav.setCurrentRow(10)
            window.nav.setCurrentRow(5)
            d = ExportDialog(window)
            d.show()
            QApplication.processEvents()
            from app.publish import Publication, Options, generate

            d.preview()
            if not d.ready:
                raise RuntimeError(d.msg.toPlainText())
            for kind, fmt in [
                ("person", "pdf"),
                ("history", "docx"),
                ("workbook", "xlsx"),
                ("website", "html"),
                ("chart", "svg"),
                ("chart", "png"),
                ("chart", "pdf"),
            ]:
                opts = Options(
                    kind=kind,
                    scope="combined"
                    if kind == "chart"
                    else "person"
                    if kind == "person"
                    else "all",
                    root=window.tree.find("@A@").i,
                    living="include",
                )
                out = generate(Publication(p, opts), fmt)
                if len(out) < 100:
                    raise RuntimeError(fmt)
            p.export(Path(temp) / "copy.ged")
            d.close()
            from app.gui_checks import exercise

            exercise(window, temp)
            from app.expansion_checks import exercise as expand

            window.select(Project(Path(temp) / "expansion.gcs", window.examplePath()))
            expand(window, temp)
        finally:
            window.p.db.close()


if __name__ == "__main__":
    from pathlib import Path
    from PySide6.QtGui import QIcon
    if sys.platform == "win32":
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("GeneaCheck.Studio")
    app = QApplication(sys.argv)
    app.setWindowIcon(QIcon(str(Path(__file__).parent / "assets" / "geneacheck.ico")))
    app.setApplicationName("GeneaCheck Studio")
    app.setStyle("Fusion")
    sys.excepthook = error
    window = Window()
    window.show()
    if len(sys.argv)==3 and sys.argv[1]=="--review-check":
        from app.review_checks import exercise
        sys.excepthook=sys.__excepthook__
        exercise(window,sys.argv[2])
        sys.exit(0)
    if "--smoke-test" in sys.argv:
        try:
            smoke(window)
        except Exception:
            sys.exit(1)
        sys.exit(0)
    if len(sys.argv) > 1:
        window.select(Project(sys.argv[1]))
    sys.exit(app.exec())
