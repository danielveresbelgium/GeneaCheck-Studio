"""Packaged checks using synthetic data and native Qt controls."""

from tempfile import TemporaryDirectory
from pathlib import Path
from PySide6.QtCore import QTimer
from .widgets import *
from . import i18n, management, backups, widgets
from .graph import Creation
from .archive import save_document, document_path


def exercise(w, folder):
    folder.mkdir(exist_ok=False)
    app = QApplication.instance()
    w.resize(1480, 1000)
    w.clock.stop()
    w.busy = True
    leaks = []

    def snap(view, name):
        if view is w and w.p:
            w.location.setText("GeneaCheck Studio · " + w.p.path.name)
        app.processEvents()
        for obj in view.findChildren(QWidget):
            if not obj.isVisible():
                continue
            values = []
            if isinstance(obj, (QLabel, QAbstractButton)):
                values.append(obj.text())
            if isinstance(obj, QTableWidget):
                values.extend(
                    obj.item(r, c).text()
                    for r in range(obj.rowCount())
                    for c in range(obj.columnCount())
                    if obj.item(r, c)
                )
            for s in values:
                for word in s.split():
                    if word in i18n.EN:
                        leaks.append((name, word))
        assert view.grab().save(str(folder / (code + "-" + name + ".png")))

    with TemporaryDirectory() as tmp:
        base = Path(tmp)
        for code in i18n.catalogs:
            widgets.nl = i18n.select(code)
            w.dark = False
            if w.p:
                w.p.db.close()
                w.p = None
            w.build()
            snap(w, "welcome")
            if code not in ("en", "nl"):
                w.nav.setCurrentRow(7)
                snap(w, "settings")
                assert w.nav.item(1).text().strip() == i18n.translate("nav.people")
                continue
            errors = []

            def fill():
                d = app.activeModalWidget()
                try:
                    assert isinstance(d, management.NewProject)
                    d.name.setText("Meadow-" + code)
                    d.location.setText(str(Path(tmp).anchor + "Projects"))
                    d.author.setText("Demo")
                    d.description.setPlainText("1890–1920")
                    snap(d, "new")
                    d.location.setText(tmp)
                    d.save()
                except Exception as e:
                    errors.append(e)
                    d.reject()

            QTimer.singleShot(60, fill)
            assert w.fileMenu.actions()[0].shortcut().toString()=="Ctrl+N"
            w.fileMenu.actions()[0].trigger()
            assert not errors, errors
            snap(w, "empty")

            def first():
                d = app.activeModalWidget()
                try:
                    assert isinstance(d, Creation)
                    for edit, v in zip(
                        d.parts[0].inputs, ["Ada", "Meadow", "1890", "York"]
                    ):
                        edit.setText(v)
                    snap(d, "first")
                    d.submit.click()
                    assert d.result(), d.feedback.text()
                except Exception as e:
                    errors.append(e)
                    d.reject()

            b = next(
                b
                for b in w.findChildren(QPushButton)
                if b.isVisible() and b.text() == t("person.add_first")
            )
            QTimer.singleShot(60, first)
            b.click()
            assert not errors, errors
            assert w.page == 8 and w.graph.root == w.tree.find(w.focusID).i
            snap(w, "tree")
            p = w.p
            src = base / "sample.txt"
            src.write_text("Synthetic", encoding="utf8")
            doc = save_document(p, "", {"title": "Register"}, src, True)
            w.saveProject()
            w.nav.setCurrentRow(7)
            backups.schedule(p.path,"daily",management.START,10)
            assert not backups.schedule(p.path,"daily",management.START,10)
            management.manual(w)
            snap(w, "backup")
            d = management.Manager(w)
            d.show()
            snap(d, "manager")
            target = base / (code + "-restored.gcs")
            from .gui_checks import drive
            app.setAttribute(Qt.ApplicationAttribute.AA_DontUseNativeDialogs,True)
            drive(d.restore,target)
            assert w.p.path==target
            assert len(backups.listing(p.path))==3
            assert (
                document_path(w.p, w.p.research["documents"][doc]).read_bytes()
                == src.read_bytes()
            )
            w.p.export(base / (code + ".ged"))
            w.select(Project(base / (code + "-example.gcs"), w.examplePath()))
            for i in range(13):
                w.nav.setCurrentRow(i)
                snap(w, str(i))
            w.dark = True
            w.build(3)
            snap(w, "dark")
        if w.p:
            w.p.db.close()
        assert not leaks, leaks
    (folder / "passed.txt").write_text(str(list(i18n.catalogs)))
