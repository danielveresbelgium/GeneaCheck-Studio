"""One read-only job per modal dialog. All Qt and SQLite work stays on its owner thread."""
from concurrent.futures import CancelledError, ThreadPoolExecutor
from threading import Event
from PySide6.QtCore import Qt, QTimer, QEventLoop
from PySide6.QtWidgets import QProgressDialog, QPushButton
from .widgets import t
from .work_progress import observer


def calculate(owner, work, stage="backups.checking_project_files"):
    import sqlite3

    project = getattr(owner, "p", None)

    def state():
        if getattr(owner, "p", None) is not project:
            raise CancelledError()
        if project is not None and hasattr(project, "db"):
            try:
                return (project.head, project.db.total_changes,
                        project.db.execute("pragma data_version").fetchone())
            except sqlite3.ProgrammingError as exc:
                raise CancelledError() from exc

    initial = state()
    stop = Event()
    latest = (stage, 0, 0)

    def update(label, done, total):
        nonlocal latest
        if stop.is_set():
            raise CancelledError()
        latest = (label, done, total)

    def compute():
        token = observer.set(update)
        try:
            return work()
        finally:
            observer.reset(token)

    class Progress(QProgressDialog):
        def reject(self):
            stop.set()

        def closeEvent(self, event):
            stop.set()
            event.ignore()

    dialog = Progress(t(stage), "", 0, 0, owner)
    button = QPushButton(t("assistant.cancel"), dialog)
    dialog.setCancelButton(button)
    # Keep modality active until the worker has actually stopped.
    button.clicked.disconnect()
    button.clicked.connect(lambda: stop.set())
    dialog.setWindowModality(Qt.ApplicationModal)
    dialog.setAutoClose(False)
    dialog.setAutoReset(False)
    dialog.canceled.connect(stop.set)
    dialog.setMinimumDuration(0)
    dialog.show()
    loop = QEventLoop()
    timer = QTimer()
    try:
        with ThreadPoolExecutor(max_workers=1) as pool:
            future = pool.submit(compute)

            def tick():
                if future.done():
                    loop.quit()
                    return
                if stop.is_set():
                    dialog.setLabelText(t("message.cancelled"))
                    button.setEnabled(False)
                    return
                label, done, total = latest
                dialog.setLabelText(t(label))
                dialog.setRange(0, total)
                if total and dialog.value() != done:
                    dialog.setValue(done)

            timer.timeout.connect(tick)
            timer.start(50)
            loop.exec()
            result = future.result()
            if stop.is_set() or state() != initial:
                raise CancelledError()
            return result
    finally:
        timer.stop()
        dialog.hide()
        dialog.deleteLater()
