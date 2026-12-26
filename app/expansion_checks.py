"""Exercise the same modal editors in source and packaged smoke tests."""

from .graph import Creation, Tree, choices
from .widgets import QApplication, QMenu, QMessageBox, QInputDialog, Qt
from PySide6.QtCore import QTimer, QPoint
from pathlib import Path


def exercise(w, temp, capture=None):
    a = QApplication.instance()

    def snap(obj, key):
        if capture:
            a.processEvents()
            assert obj.grab().save(str(Path(capture) / (key + ".png")))

    p = w.p
    w.nav.setCurrentRow(1)
    errors = []

    def fill(key, values, existing=""):
        d = a.activeModalWidget()
        try:
            assert isinstance(d, Creation)
            for m, (first, last, birth, place) in zip(d.parts, values):
                for edit, v in zip(m.inputs, [first, last, birth, place]):
                    edit.setText(v)
            if existing:
                d.mode.setCurrentIndex(1)
                d.existing.setCurrentIndex(d.existing.findData(existing))
            if key == "spouse":
                d.events["MARR"].setText("1882")
            if key == "person":
                d.parts[0].data["OCCU"].setText("Printer")
                d.parts[0].sources[0][1].setCheckState(Qt.Checked)
            snap(d, key)
            d.submit.click()
            assert d.result(), d.feedback.text()
        except BaseException as e:
            errors.append(e)
            if d:
                d.reject()

    def run(key, values, func, existing=""):
        head = p.head
        QTimer.singleShot(60, lambda: fill(key, values, existing))
        func()
        a.processEvents()
        if errors:
            raise errors[0]
        assert p.head == head + 1

    run("person", [("Ada", "Hart", "about 1860", "York")], lambda: w.create(""))
    x = w.focusID
    w.nav.setCurrentRow(8)
    a.processEvents()
    g = w.graph
    g.setRoot(g.tree.find(x).i)
    a.processEvents()

    def menu():
        m = a.activePopupWidget()
        if isinstance(m, QMenu):
            snap(m, "menu")
            m.close()

    QTimer.singleShot(100, menu)
    g.menu(g.root, w.mapToGlobal(QPoint(260, 80)))
    from PySide6.QtGui import QCursor
    from .graph import tree_actions
    expected = QCursor.pos()
    observed = []
    def inspect_actions():
        popup = a.activePopupWidget()
        if isinstance(popup, QMenu):
            observed.append((popup.geometry(), len(popup.actions())))
            popup.close()
    QTimer.singleShot(100, inspect_actions)
    g.actions_button.click()
    assert observed and observed[0][1] >= len(tree_actions(QMenu()))
    screen = a.screenAt(expected)
    if screen and screen.availableGeometry().contains(observed[0][0]):
        rect = observed[0][0]
        assert rect.adjusted(-8, -8, 8, 8).contains(expected)
    zoom = g.view.transform().m11()

    def add(key, values):
        run(key, values, lambda: w.graph.expand(w.graph.root, key))
        assert w.graph.tree.find(x).i == w.graph.root

    add(
        "parents", [("James", "Hart", "1831", "Hull"), ("Mary", "Wood", "1835", "York")]
    )
    assert (
        len(w.graph.cards) == 3 and abs(zoom - w.graph.view.transform().m11()) < 0.001
    )
    add("spouse", [("Arthur", "Bell", "1859", "Leeds")])
    add("child", [("Clara", "Bell", "1884", "York")])
    assert len(w.graph.cards) == 5
    w.graph.view.fit()
    snap(w, "tree")
    d = Creation(w, x, "sibling", link=True)
    d.show()
    a.processEvents()
    d.existing.setCurrentIndex(d.existing.findData("@A@"))
    snap(d, "link")
    d.close()
    from .publish import Publication, Options, generate

    for kind, fmt in [
        ("history", "docx"),
        ("history", "pdf"),
        ("workbook", "xlsx"),
        ("workbook", "csv"),
        ("workbook", "md"),
        ("website", "html"),
        ("chart", "png"),
        ("chart", "svg"),
    ]:
        opts = Options(
            kind=kind,
            scope="combined" if kind == "chart" else "all",
            root=w.graph.root,
            living="include",
        )
        data = generate(Publication(p, opts), fmt)
        assert len(data) > 100
        if fmt in ("csv", "md", "html", "svg"):
            assert b"Hart" in data and b"Clara" in data
    for ext in ["ged", "json", "csv", "md"]:
        p.export(Path(temp) / ("expanded." + ext))
    assert b"Ada /Hart/" in (Path(temp) / "expanded.ged").read_bytes()
