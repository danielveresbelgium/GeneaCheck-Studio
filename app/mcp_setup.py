from pathlib import Path
import json
from . import local_files
from .widgets import (QDialog,QVBoxLayout,QLabel,QLineEdit,QPushButton,QFileDialog,
                      QCheckBox,QComboBox,QPlainTextEdit,QApplication,t)
import sys
from . import mcp_access
from PySide6.QtWidgets import QMessageBox


def snippet(exe, project, claude, submit=False, living=False, reports=False, edit=False, unsloth=False):
    args = ["--project", project.as_posix()]
    for enabled, flag in zip((submit, living, reports), ("--submit","--living","--reports")):
        if enabled:
            args.append(flag)
    if edit:
        args.append("--edit")
    config = dict(command=exe.as_posix(), args=args)
    if unsloth:
        return f'"{exe.as_posix()}" --project "{project.as_posix()}"' + "".join(" " + flag for flag in args[2:])
    if claude:
        return json.dumps({"mcpServers":{"geneacheck":config}}, ensure_ascii=False, indent=2)
    return ("[mcp_servers.geneacheck]\ncommand = " + json.dumps(config["command"],ensure_ascii=False)
            + "\nargs = " + json.dumps(args,ensure_ascii=False)
            + "\nstartup_timeout_sec = 90\ntool_timeout_sec = 120")


class Setup(QDialog):
    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle(t("setup.title"))
        self.resize(650,520)
        box = QVBoxLayout(self)
        hint = QLabel(t("setup.hint"))
        hint.setWordWrap(True)
        box.addWidget(hint)
        exe = Path(sys.executable).with_name("geneacheck-mcp.exe")
        if not getattr(sys,"frozen",False):
            from . import VERSION
            exe = Path(__file__).resolve().parents[1]/"dist"/VERSION/"GeneaCheck"/exe.name
        box.addWidget(QLineEdit(str(exe), readOnly=True))
        project = QLineEdit(str(parent.p.path.absolute()) if parent.p else "",readOnly=True)
        box.addWidget(project)
        browse = QPushButton(t("setup.choose"))
        box.addWidget(browse)
        client = QComboBox()
        client.addItems(["Codex","Claude Desktop","Unsloth Desktop"])
        client.setCurrentIndex(2)
        box.addWidget(client)
        self.access = QComboBox()
        self.access.addItems([t("access.read_only"), t("access.research"), t("access.edit")])
        box.addWidget(self.access)
        explanation = QLabel(t("access.hint"))
        explanation.setWordWrap(True)
        box.addWidget(explanation)
        self.save_access = QPushButton(t("access.save"))
        box.addWidget(self.save_access)
        options = [QCheckBox(t(key)) for key in ("setup.living","setup.reports")]
        from .privacy_ui import warning
        notice = QLabel(warning())
        notice.setWordWrap(True)
        box.addWidget(notice)
        for option in options:
            box.addWidget(option)
        output = QPlainTextEdit(readOnly=True)
        box.addWidget(output)
        copy = QPushButton(t("setup.copy"))
        box.addWidget(copy)

        def refresh():
            path = Path(project.text())
            available = local_files.local_file(path) and path.suffix.lower()==".gcs"
            level = self.access.currentIndex()
            self.save_access.setEnabled(available)
            valid = exe.is_file() and available
            saved = available and mcp_access.load(path).mode == mcp_access.MODES[level]
            if available and not saved:
                explanation.setText(t("access.hint"))
                copy.setEnabled(False)
                output.setPlainText(t("access.save"))
                return
            copy.setEnabled(valid)
            output.setPlainText(snippet(exe,path,client.currentIndex()==1,
                level == 1, *(o.isChecked() for o in options), edit=level == 2, unsloth=client.currentIndex()==2)
                if valid else t("setup.missing"))

        def load():
            path = Path(project.text())
            mode = mcp_access.load(path).mode if local_files.local_file(path) else "read_only"
            self.access.setCurrentIndex(mcp_access.MODES.index(mode))
            refresh()

        def save():
            path = Path(project.text())
            try:
                mcp_access.save(path, mcp_access.MODES[self.access.currentIndex()])
                if parent.p and parent.p.path.samefile(path):
                    from .mcp_review import start
                    start(parent)
                    if self.access.currentIndex() == 2 and not getattr(parent, "branch_server", None):
                        QMessageBox.warning(self, self.windowTitle(), t("access.unavailable"))
                refresh()
                explanation.setText(t("access.saved") + " " + t("access.hint"))
            except OSError:
                QMessageBox.warning(self, self.windowTitle(), t("access.denied"))

        def choose():
            path,_ = QFileDialog.getOpenFileName(self,t("setup.choose"),"","GeneaCheck (*.gcs)")
            if path:
                project.setText(path)
                load()

        browse.clicked.connect(choose)
        copy.clicked.connect(lambda: QApplication.clipboard().setText(output.toPlainText()))
        client.currentIndexChanged.connect(refresh)
        self.access.currentIndexChanged.connect(refresh)
        self.save_access.clicked.connect(save)
        for option in options:
            option.toggled.connect(refresh)
        load()
