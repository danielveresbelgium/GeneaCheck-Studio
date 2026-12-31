from datetime import datetime
import os
from PySide6.QtGui import QDesktopServices
from PySide6.QtCore import QUrl, QStandardPaths
from . import local_files
from .widgets import *
from . import backups, i18n

START = datetime.now()
FREQUENCY = dict(
    daily="management.once_per_day",
    weekly="management.once_per_week",
    session="management.once_per_session",
    off="management.disabled",
)
TYPES = dict(
    scheduled="management.scheduled",
    manual="management.manual",
    protective="management.protective",
    legacy="management.legacy",
)
REASONS = dict(
    FREQUENCY,
    **TYPES,
    merge="management.merge",
    restore="management.restore",
    batch="management.batch_change",
    delete="management.deletion",
    migration="management.migration",
    **{"import": "management.discovery_import"},
)


def open_folder(directory):
    directory.mkdir(exist_ok=True)
    QDesktopServices.openUrl(QUrl.fromLocalFile(str(directory)))


class NewProject(QDialog):
    def __init__(self, window):
        super().__init__(window)
        self.setWindowTitle(t("project.new"))
        self.setMinimumWidth(530)
        box = QVBoxLayout(self)
        grid = QFormLayout()
        box.addLayout(grid)
        self.name = QLineEdit()
        self.location = QLineEdit(
            QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        )
        self.author = QLineEdit()
        self.description = QPlainTextEdit()
        grid.addRow(t("management.project_name"), self.name)
        path = QHBoxLayout()
        path.addWidget(self.location)
        button(path, "management.browse", self.browse)
        grid.addRow(t("management.folder"), path)
        grid.addRow(t("management.researcher_optional"), self.author)
        grid.addRow(t("management.description_optional"), self.description)
        confirm(self, box, self.save)

    def browse(self):
        path = QFileDialog.getExistingDirectory(
            self, t("management.folder"), self.location.text()
        )
        if path:
            self.location.setText(path)

    def save(self):
        name = self.name.text().strip()
        directory = Path(self.location.text())
        if (
            not directory.is_absolute()
            or not local_files.local_dir(directory)
            or not name
            or name in (".", "..")
            or Path(name).name != name
            or os.path.isreserved(name)
        ):
            QMessageBox.warning(
                self, self.windowTitle(), t("management.choose_a_valid_name_and_folder")
            )
            return
        if self.parent().p:
            self.parent().p.save()
        if local_files.local(directory / (name + ".gcs")).exists():
            QMessageBox.warning(self, self.windowTitle(), t("project.occupied"))
            return
        self.project = Project.new(
            directory / (name + ".gcs"),
            name,
            self.author.text(),
            self.description.toPlainText(),
        )
        self.accept()


def scheduled(w):
    if (
        not w.p
        or not w.isVisible()
        or QApplication.activeModalWidget()
        or getattr(w, "busy", False)
    ):
        return
    path = w.p.path
    frequency, keep, _ = backups.read_options()
    try:
        if local_files.local_file(path) and backups.due(path, frequency, START, datetime.now()):
            w.busy = True
            w.p.save()
            backups.run_task(lambda: backups.schedule(path, frequency, START, keep))
            if w.page == 7:
                w.refresh()
    except Exception as exc:
        w.statusBar().showMessage(t("management.backup_failed") + " · " + t(str(exc)))
    finally:
        w.busy = False


def settings(w, box):
    from .mcp_setup import Setup
    from . import privacy_ui
    privacy_button = QPushButton(privacy_ui.title().replace("&", "&&"))
    privacy_button.clicked.connect(lambda: privacy_ui.Settings(w).exec())
    box.addWidget(privacy_button)
    button(box, "setup.title", lambda: Setup(w).exec())
    g = QGroupBox(t("management.backups"))
    box.addWidget(g)
    v = QVBoxLayout(g)
    bar = row(v)
    freq, keep, protect = backups.read_options()
    bar.addWidget(QLabel(t("management.automatic_backups")))
    c = combo(bar, list(FREQUENCY.values()))
    c.setCurrentIndex(list(FREQUENCY).index(freq))
    c.activated.connect(
        lambda j: w.cfg.setValue("backup/frequency", list(FREQUENCY)[j])
    )
    bar.addWidget(QLabel(t("management.keep_scheduled_copies")))
    counts = [5, 10, 20, 50, 0]
    k = combo(bar, ["5", "10", "20", "50", "management.unlimited"])
    k.setCurrentIndex(counts.index(keep))
    k.activated.connect(lambda j: w.cfg.setValue("backup/keep", counts[j]))
    check = QCheckBox(t("management.protect_critical_operations"))
    check.setChecked(protect)
    check.toggled.connect(lambda on: w.cfg.setValue("backup/protect", str(int(on))))
    check.setToolTip(t("backup.disabled_hint"))
    v.addWidget(check)
    if w.p:
        try:
            rows = backups.listing(w.p.path)
        except (ValueError,OSError) as exc:
            v.addWidget(QLabel(t(str(exc))))
            return
        v.addWidget(
            QLabel(
                t("management.last_backup")
                + " · "
                + (rows[0][1]["date"][:19].replace("T", " ") if rows else "—")
            )
        )
        bar = row(v)
        button(bar, "management.create_backup_now", lambda: manual(w))
        button(bar, "management.manage_backups", lambda: Manager(w).exec())
        button(
            bar,
            "management.open_backup_folder",
            lambda: open_folder(backups.folder(w.p.path)),
        )


def manual(w):
    w.p.save()
    path = w.p.path
    backups.run_task(lambda: backups.create(path, "manual", "manual"))
    w.refresh()


class Manager(QDialog):
    def __init__(self, w):
        super().__init__(w)
        self.w = w
        self.setWindowTitle(t("management.manage_backups"))
        self.resize(930, 470)
        box = QVBoxLayout(self)
        self.table = QTableWidget(0, 6)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setHorizontalHeaderLabels(
            list(
                map(
                    t,
                    [
                        "Project",
                        "management.date_and_time",
                        "Type",
                        "management.reason",
                        "management.size",
                        "management.version",
                    ],
                )
            )
        )
        box.addWidget(self.table)
        box.addWidget(QLabel(t("backup.other")))
        bar = row(box)
        button(bar, "management.create_backup_now", self.make)
        button(bar, "management.restore_from_backup", self.restore)
        button(bar, "management.delete_selected_backup", self.delete)
        button(bar, "assistant.close", self.reject)
        self.refresh()

    def make(self):
        manual(self.w)
        self.refresh()

    def refresh(self):
        self.items = backups.listing(self.w.p.path)
        self.setWindowTitle(
            t("management.manage_backups")
            + " · "
            + i18n.translate("backup.count", count=len(self.items))
        )
        self.table.setRowCount(len(self.items))
        for i, (path, d) in enumerate(self.items):
            for j, value in enumerate(
                [
                    d["project"],
                    d["date"][:19].replace("T", " "),
                    t(TYPES[d["type"]]),
                    t(REASONS.get(d["reason"], "—")),
                    f"{d['size']:,} B",
                    d["version"],
                ]
            ):
                self.table.setItem(i, j, QTableWidgetItem(value))
        self.table.resizeColumnsToContents()
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.selectRow(0)

    def approved(self, question):
        return (
            self.table.currentRow() >= 0
            and QMessageBox.question(
                self,
                self.windowTitle(),
                t(question),
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No,
            )
            == QMessageBox.Yes
        )

    def delete(self):
        if self.approved("management.permanently_delete_this_backup"):
            file = self.items[self.table.currentRow()][0]
            backups.run_task(lambda: backups.remove(self.w.p.path, file))
            self.refresh()
            self.w.refresh()

    def restore(self):
        if not self.approved("management.protect_the_current_project_and_restore_into"):
            return
        file = self.items[self.table.currentRow()][0]
        dest, _ = QFileDialog.getSaveFileName(
            self,
            t("backup.new_file"),
            "",
            "GeneaCheck (*.gcs)",
            options=QFileDialog.DontConfirmOverwrite,
        )
        if dest:
            if not dest.lower().endswith(".gcs"):
                dest += ".gcs"
            self.w.p.save()
            backups.run_task(lambda: backups.restore(self.w.p.path, file, Path(dest)))
            self.accept()
            self.w.select(Project(dest))
