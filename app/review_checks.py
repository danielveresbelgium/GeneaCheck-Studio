"""Synthetic-only packaged GUI exercise. No provider calls or settings writes."""

from tempfile import TemporaryDirectory
from pathlib import Path
from PySide6.QtCore import QTimer
from . import assistant, research as r, widgets
from .widgets import QApplication, QMessageBox, Project, QComboBox
from .discoveries import Results


def exercise(w, folder):
    folder = Path(folder)
    folder.mkdir(exist_ok=False)
    app = QApplication.instance()
    from contextlib import ExitStack

    with TemporaryDirectory() as temp, ExitStack() as stack:
        p = Project(Path(temp) / "review.gcs", w.examplePath())
        stack.callback(p.db.close)
        w.select(p)
        phrase = "Thomas Bennett, carpenter of Whitby, son of William Bennett."
        evidence = dict(
            name="Whitby · Synthetic register",
            reference="Sample 17",
            text=phrase,
            url="",
            method="manual",
            access="",
        )
        evidence["class"] = r.classes[1]
        claim = dict.fromkeys(r.fields, "") | dict(
            kind="father",
            value="William Bennett",
            identity="Whitby, carpenter",
            quote=phrase,
        )
        row = dict(
            target="@A@",
            claim=claim,
            evidence=evidence,
            status="Pending",
            objectives=["Parents"],
            researchDate="2026-12-22",
            operation="synthetic",
        )
        rows = [
            row,
            row
            | dict(
                target="@B@",
                objectives=["Birth"],
                operationOutcome="manual",
                operation="other",
                claim=dict.fromkeys(r.fields, "") | dict(kind="hypothesis"),
                evidence=dict(
                    name="",
                    reference="",
                    text="",
                    url="",
                    method="manual_required",
                    selected="AGATHA",
                    website="https://agatha.arch.be",
                    access="",
                    **{"class": ""},
                ),
            ),
        ]
        r.review(p, rows)
        errors = []

        def snap(widget, key):
            w.location.setText(
                widgets.t("Fictional example|Fictief voorbeeld") + " · review.gcs"
            )
            app.processEvents()
            if not widget.grab().save(str(folder / (key + ".png"))):
                raise RuntimeError(key)

        for nl in (False, True):
            for dark in (False, True):
                widgets.nl = nl
                w.dark = dark
                w.resize(1430, 920)
                w.build(12)
                key = ("nl" if nl else "en") + ("-dark" if dark else "-light")
                v = w.discoveries
                snap(w, key)
                v.search.setText("Thomas Bennett")
                assert v.table.rowCount() == 1 and v.buttons["accept"].isEnabled()
                v.search.clear()
                v.advanced.click()
                assert "@A@" in v.raw.toPlainText()

                def inspect():
                    d = app.activeModalWidget()
                    try:
                        panel = d.findChild(Results)
                        assert not panel.raw.isVisible()
                        snap(d, key + "-dialog")
                        panel.table.selectAll()

                        def decline():
                            box = app.activeModalWidget()
                            box.button(QMessageBox.No).click()

                        QTimer.singleShot(60, decline)
                        panel.buttons["selected"].click()
                        assert len(panel.rows) == 2
                    except Exception as e:
                        errors.append(e)
                    finally:
                        d.reject()

                QTimer.singleShot(120, inspect)
                assistant.discover(w)
                if errors:
                    raise errors[0]

        from PySide6.QtWidgets import QCheckBox, QLineEdit, QPushButton

        def approve_review():
            d = app.activeModalWidget()
            try:
                d.findChild(QLineEdit, "verification").setText(
                    "Synthetic Whitby occupation check"
                )
                d.findChild(QCheckBox).click()
                d.findChild(QPushButton, "main").click()
            except Exception as exc:
                errors.append(exc)
                d.reject()

        v.table.setCurrentCell(0, 0)
        QTimer.singleShot(100, approve_review)
        v.buttons["accept"].click()
        if errors:
            raise errors[0]
        assert v.buttons["import"].isEnabled()

        def approve_import():
            d = app.activeModalWidget()
            d.findChild(QCheckBox).click()
            d.findChild(QPushButton, "main").click()

        QTimer.singleShot(100, approve_import)
        v.buttons["import"].click()
        assert "William Bennett" in p.s
        saved = p.s
        v = w.discoveries

        def approve():
            box = app.activeModalWidget()
            box.button(QMessageBox.Yes).click()

        v.table.selectAll()
        QTimer.singleShot(80, approve)
        v.buttons["selected"].click()
        assert not p.marks["_discoveries"] and p.s == saved
        w.step(-1)
        assert len(p.marks["_discoveries"]) == 2
        widgets.nl = False
        w.dark = False
        w.build(1)
        snap(w, "people")
        w.nav.setCurrentRow(2)
        snap(w, "families")

        def assigned():
            d = app.activeModalWidget()
            try:
                assert d.findChild(QComboBox, "researchPerson").currentData() == "@B@"
            except Exception as e:
                errors.append(e)
            finally:
                d.reject()

        QTimer.singleShot(120, assigned)
        assistant.launch(w, "@B@")
        if errors:
            raise errors[0]
        p.db.close()
