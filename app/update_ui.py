"""Optional checks run off the GUI thread. All UI decisions stay on the GUI thread."""
from pathlib import Path
from queue import SimpleQueue
import sys
from threading import Thread

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (QDialog, QFileDialog, QLabel, QMessageBox,
                               QPlainTextEdit, QPushButton, QVBoxLayout)
from . import VERSION, updates
from .i18n import translate as t


def background(window, job, finish):
    results = SimpleQueue()
    timer = QTimer(window)

    def work():
        try:
            results.put((True, job()))
        except Exception:
            results.put((False, None))

    def poll():
        if not results.empty():
            timer.stop()
            timer.deleteLater()
            window.update_busy = False
            window.statusBar().clearMessage()
            finish(*results.get())

    window.update_busy = True
    window.statusBar().showMessage(t("update.busy"))
    timer.timeout.connect(poll)
    timer.start(150)
    Thread(target=work, daemon=True).start()


def check(window, automatic=False):
    if getattr(window, "update_busy", False):
        window.statusBar().showMessage(t("update.busy"))
        return
    installed = (Path(sys.executable).parent / "installed.ini").is_file()
    title = t("update.check")

    def ready(ok, release):
        if not ok or not release:
            if not automatic:
                QMessageBox.information(window, title, t("update.current") if ok else t("update.offline"))
            return
        dialog = QDialog(window)
        dialog.setWindowTitle(title)
        dialog.resize(640, 430)
        layout = QVBoxLayout(dialog)
        edition = t("update.installed") if installed else t("update.portable")
        layout.addWidget(QLabel(f"{edition}  ·  {VERSION}  →  {release.version}"))
        notes = QPlainTextEdit()
        notes.setReadOnly(True)
        notes.setPlainText(release.notes or t("update.empty"))
        layout.addWidget(notes)
        message = QLabel(t("update.verify") if release.digest else t("update.unavailable"))
        message.setWordWrap(True)
        layout.addWidget(message)
        button = QPushButton(t("update.download"))
        button.setEnabled(bool(release.digest))
        button.clicked.connect(dialog.accept)
        layout.addWidget(button)
        cancel = QPushButton(t("update.later"))
        cancel.clicked.connect(dialog.reject)
        cancel.setDefault(True)
        layout.addWidget(cancel)
        accepted = dialog.exec()
        dialog.deleteLater()
        if accepted and release.digest:
            folder = QFileDialog.getExistingDirectory(window, t("update.folder"))
            if folder:
                background(window, lambda: updates.download(release, folder), downloaded)

    def downloaded(ok, path):
        if not ok:
            QMessageBox.warning(window, title, t("update.failed"))
            return
        box = QMessageBox(window)
        box.setWindowTitle(title)
        box.setTextFormat(Qt.PlainText)
        box.setText(t("update.setup") if installed else t("update.extract"))
        box.setInformativeText(f"{path}")
        box.exec()

    background(window, lambda: updates.latest(installed), ready)


def menu(window, help_menu):
    help_menu.addAction(t("update.check"), lambda: check(window))
    auto = help_menu.addAction(t("update.auto"))
    auto.setCheckable(True)
    auto.setChecked(window.cfg.value("updates/stable", "0") == "1")
    auto.toggled.connect(lambda enabled: window.cfg.setValue("updates/stable", str(int(enabled))))


def startup(window):
    if window.cfg.value("updates/stable", "0") == "1":
        QTimer.singleShot(2000, window, lambda: check(window, True))
