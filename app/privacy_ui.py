"""Local-only review. Excluded records never become a protocol tool."""
from PySide6.QtWidgets import (QDialog, QVBoxLayout, QLabel, QComboBox, QSpinBox,
    QPushButton, QDialogButtonBox, QFormLayout, QTreeWidget, QTreeWidgetItem, QMessageBox)
from . import api, i18n, privacy


def tr(en, nl):
    return nl if i18n.current == "nl" else en


def title():
    return tr("Privacy & Research", "Privacy en onderzoek")


def warning():
    return tr("MCP clients can forward names and family data to websites or cloud models. "
              "Use an offline client. Local access gives no permission to share. "
              "Restart MCP after changes. --living overrides these settings.",
              "MCP-clients kunnen namen en familiegegevens naar websites of cloudmodellen sturen. "
              "Gebruik een offline client. Lokale toegang geeft geen toestemming om te delen. "
              "Herstart MCP na wijzigingen. --living heeft voorrang.")


class Settings(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(title())
        self.resize(690, 530)
        self.project = parent.p
        layout = QVBoxLayout(self)
        heading = QLabel(title())
        heading.setStyleSheet("font-size:21px;font-weight:600")
        layout.addWidget(heading)
        form = QFormLayout()
        layout.addLayout(form)
        self.mode = QComboBox()
        self.mode.addItems([tr("Strict privacy", "Strikte privacy"),
                            tr("Historical research", "Historisch onderzoek"),
                            tr("Unrestricted local research", "Onbeperkt lokaal onderzoek")])
        self.age = QSpinBox()
        self.age.setRange(1, 999)
        saved = privacy.load()
        self.mode.setCurrentIndex(privacy.MODES.index(saved.mode))
        self.age.setValue(saved.age)
        form.addRow(tr("Research mode", "Onderzoeksmodus"), self.mode)
        form.addRow(tr("Age threshold in years", "Leeftijdsgrens in jaren"), self.age)
        self.description = QLabel()
        self.description.setWordWrap(True)
        layout.addWidget(self.description)
        notice = QLabel(warning())
        notice.setWordWrap(True)
        notice.setStyleSheet("background:#fff0ce;color:#593805;padding:12px")
        layout.addWidget(notice)
        self.count = QLabel()
        layout.addWidget(self.count)
        self.rows = QTreeWidget()
        self.rows.setRootIsDecorated(False)
        self.rows.setHeaderLabels(["ID", tr("Name", "Naam"), tr("Reason for exclusion", "Reden voor uitsluiting")])
        self.rows.setColumnWidth(1, 260)
        layout.addWidget(self.rows)
        buttons = QDialogButtonBox()
        buttons.addButton(tr("Save", "Opslaan"), QDialogButtonBox.ButtonRole.AcceptRole)
        buttons.addButton(tr("Cancel", "Annuleren"), QDialogButtonBox.ButtonRole.RejectRole)
        buttons.accepted.connect(self.persist)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.mode.currentIndexChanged.connect(self.refresh)
        self.age.valueChanged.connect(self.refresh)
        self.refresh()

    def selection(self):
        return privacy.Policy(privacy.MODES[self.mode.currentIndex()], self.age.value())

    def refresh(self):
        policy = self.selection()
        self.age.setEnabled(policy.mode == "historical")
        self.description.setText([
            tr("Only confirmed deaths.", "Alleen bevestigd overleden personen."),
            tr("Confirmed and presumed deaths. The latest possible birth or baptism must meet the threshold.",
               "Bevestigd en vermoedelijk overleden personen. Ook de laatst mogelijke geboorte of doop moet de grens halen."),
            tr("All people, including living people, are visible to research tools and MCP.",
               "Onderzoekstools en MCP zien alle personen, ook wie mogelijk nog leeft.")
        ][self.mode.currentIndex()])
        self.rows.clear()
        labels = dict(ambiguous=tr("Ambiguous ID", "Dubbel ID"),
                      presumed_deceased=tr("Presumed deceased", "Vermoedelijk overleden"),
                      potentially_living=tr("Potentially living", "Mogelijk levend"),
                      unknown=tr("Unknown • insufficient dates", "Onbekend • onvoldoende datums"))
        if self.project:
            for x, name, reason in api.privacy_review(self.project, policy):
                QTreeWidgetItem(self.rows, [x, name, labels[reason]])
        self.count.setText((tr("Local review · excluded", "Lokale controle · uitgesloten") +
                            f" ({self.rows.topLevelItemCount()})") if self.project else
                           tr("Open a project to review exclusions.", "Open een project voor de lokale controle."))

    def persist(self):
        policy = self.selection()
        if policy.mode == "unrestricted" and QMessageBox.warning(
                self, title(), warning(), QMessageBox.Yes | QMessageBox.No, QMessageBox.No) != QMessageBox.Yes:
            return
        try:
            privacy.save(policy)
        except OSError:
            QMessageBox.critical(self, title(), tr("Could not save settings.", "Opslaan mislukt."))
            return
        self.accept()

