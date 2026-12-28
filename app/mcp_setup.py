from pathlib import Path
import json
from .widgets import (QDialog,QVBoxLayout,QLabel,QLineEdit,QPushButton,QFileDialog,
                      QCheckBox,QComboBox,QPlainTextEdit,QApplication,t)
import sys


def snippet(exe, project, claude, submit=False, living=False, reports=False):
    args = ["--project", project.as_posix()]
    for enabled, flag in zip((submit, living, reports), ("--submit","--living","--reports")):
        if enabled:
            args.append(flag)
    config = dict(command=exe.as_posix(), args=args)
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
        client.addItems(["Codex","Claude Desktop"])
        box.addWidget(client)
        options = [QCheckBox(t(key)) for key in ("setup.submit","setup.living","setup.reports")]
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
            valid = exe.is_file() and path.is_file() and path.suffix.lower()==".gcs"
            copy.setEnabled(valid)
            output.setPlainText(snippet(exe,path,client.currentIndex()==1,
                *(o.isChecked() for o in options)) if valid else t("setup.missing"))

        def choose():
            path,_ = QFileDialog.getOpenFileName(self,t("setup.choose"),"","GeneaCheck (*.gcs)")
            if path:
                project.setText(path)
                refresh()

        browse.clicked.connect(choose)
        copy.clicked.connect(lambda: QApplication.clipboard().setText(output.toPlainText()))
        client.currentIndexChanged.connect(refresh)
        for option in options:
            option.toggled.connect(refresh)
        refresh()
