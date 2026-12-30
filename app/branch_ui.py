"""Local family tree dialog. Only the core decides which links may be removed."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QCheckBox, QDialog, QHBoxLayout, QLabel, QMessageBox, QPlainTextEdit,
    QPushButton, QTabWidget, QVBoxLayout,
)

from . import branch
from .i18n import reference
from .presentation import name
from .tree import Tree
from .widgets import t


def failure(error):
    code = str(error.args[0]) if error.args else ""
    if code == "branch.cycle":
        return t(code) + "\n" + " → ".join(error.args[1])
    if code == "branch.research_link":
        return t(code)
    if code == "kinship.ambiguous_link":
        return t("branch.ambiguous")
    if code == "merge.unresolved_reference":
        return t("branch.reference") + "\n" + " · ".join(error.args[1:])
    if code in ("project.reopen_project", reference("message.project_changed_on_disk_reopen_it_before")):
        return t("branch.stale")
    return t("branch.failed") + "\n" + t(str(error))


class BranchDialog(QDialog):
    def __init__(self, window, root):
        super().__init__(window)
        self.setWindowTitle(t("branch.title"))
        self.setStyleSheet("""
            QCheckBox::indicator {width: 14px; height: 14px; border: 2px solid #718796;
                                  border-radius: 3px; background: white}
            QCheckBox::indicator:checked {background: #087868; border-color: #087868}
            QCheckBox:checked {font-weight: bold}
            QCheckBox:focus {border-bottom: 1px solid #1aaa96}
            QTabBar::tab {padding: 7px 12px; border-bottom: 2px solid #718796}
            QTabBar::tab:selected {background: #087868; color: white; border-color: #1aaa96}
            QPushButton:default {border: 2px solid #1aaa96}
            QPushButton:disabled {color: #78868e; border-style: dotted}
        """)
        self.resize(760, 580)
        self.project = window.p
        self.authorization = None
        self.revision = self.project.head
        self.root = root
        self.tree = Tree(self.project)
        self.person = self.describe(root)
        box = QVBoxLayout(self)

        def label(text):
            widget = QLabel()
            widget.setTextFormat(Qt.PlainText)
            widget.setWordWrap(True)
            widget.setText(text)
            box.addWidget(widget)
            return widget

        label(self.person)
        options = QHBoxLayout()
        box.addLayout(options)
        self.include_root = QCheckBox()
        self.partners = QCheckBox()
        for option in (self.include_root, self.partners):
            options.addWidget(option)
            option.toggled.connect(self.recalculate)
        self.summary = label("")
        self.tabs = QTabWidget()
        box.addWidget(self.tabs, 1)
        label(t("branch.notice"))
        buttons = QHBoxLayout()
        box.addLayout(buttons)
        buttons.addStretch()
        self.review = QPushButton(t("branch.review"))
        self.review.setAutoDefault(False)
        self.review.clicked.connect(self.confirm)
        buttons.addWidget(self.review)
        self.cancel = QPushButton(t("assistant.cancel"))
        self.cancel.clicked.connect(self.reject)
        self.cancel.setDefault(True)
        self.cancel.setFocus()
        buttons.addWidget(self.cancel)
        self.recalculate()

    def describe(self, key):
        return f"{name(self.tree, self.tree.find(key))}  {key}"

    def page(self, title, sections):
        view = QPlainTextEdit()
        view.setReadOnly(True)
        view.setPlainText("\n\n".join(
            f"{t(key)} ({len(rows)})\n" + ("\n".join(rows) or t("branch.none"))
            for key, rows in sections
        ))
        self.tabs.addTab(view, t(title))

    def clear_plan(self):
        self.plan = None
        self.review.setEnabled(False)
        while self.tabs.count():
            page = self.tabs.widget(0)
            self.tabs.removeTab(0)
            page.deleteLater()

    def block(self, error):
        self.clear_plan()
        self.summary.setText(t("branch.blocked"))
        detail = QPlainTextEdit()
        detail.setReadOnly(True)
        detail.setPlainText(failure(error))
        self.tabs.addTab(detail, t("branch.blocked"))

    def recalculate(self):
        self.clear_plan()
        for option, key in ((self.include_root, "branch.root"), (self.partners, "branch.partners")):
            answer = t("message.yes") if option.isChecked() else t("message.no")
            option.setText(f"{t(key)} · {answer}")
        try:
            if self.parent().p is not self.project or self.project.head != self.revision:
                raise ValueError("project.reopen_project")
            plan = branch.preview(self.project, self.root,
                                  include_root=self.include_root.isChecked(),
                                  include_partners=self.partners.isChecked())
            self.populate(plan)
        except Exception as error:
            self.block(error)
            return
        self.plan = plan
        self.review.setEnabled(bool(plan.people))

    def populate(self, plan):
        def records(keys):
            return [self.describe(key) for key in sorted(keys)]

        self.summary.setText(t("branch.summary").format(
            revision=plan.revision, count=len(plan.descendants), families=len(plan.involved)
        ) + ("" if plan.people else "\n" + t("branch.empty")))
        self.page("branch.remove", [("nav.people", records(plan.people)),
                                    ("nav.families", records(plan.families))])
        others = {plan.root, *plan.descendants, *plan.partners} - set(plan.people) - set(plan.protected)
        self.page("branch.kept", [
            ("branch.protected", records(plan.protected)),
            ("nav.people", records(others)),
            ("nav.families", records(set(plan.involved) - set(plan.families))),
            ("branch.boundary", records(plan.boundary_families)),
        ])
        removed = set(plan.removed_links)
        retained = []
        for fid in plan.involved + plan.boundary_families:
            for node in self.tree.find(fid).kids:
                if node.tag in ("HUSB", "WIFE", "CHIL"):
                    edge = (fid, node.tag, node.value)
                    if edge not in removed:
                        retained.append(edge)
                        retained.append((node.value, "FAMC" if node.tag == "CHIL" else "FAMS", fid))

        def links(edges):
            return [f"{a}  ·  {t('edit.' + tag)} ({tag})  →  {self.describe(b)}"
                    for a, tag, b in edges]

        self.page("branch.links", [("branch.remove", links(plan.removed_links)),
                                   ("branch.kept", links(retained))])

    def confirm(self):
        plan = self.plan
        if not plan or not plan.people:
            return
        prompt = QMessageBox(self)
        prompt.setIcon(QMessageBox.Warning)
        prompt.setWindowTitle(self.windowTitle())
        prompt.setTextFormat(Qt.PlainText)
        prompt.setText(t("branch.confirm").format(
            people=len(plan.people), families=len(plan.families), person=self.person))
        cancel = prompt.addButton(t("assistant.cancel"), QMessageBox.RejectRole)
        delete = prompt.addButton(t("branch.title"), QMessageBox.DestructiveRole)
        prompt.setDefaultButton(cancel)
        prompt.setEscapeButton(cancel)
        prompt.exec()
        if prompt.clickedButton() != delete:
            return
        self.review.setEnabled(False)
        try:
            if self.parent().p is not self.project or self.plan is not plan:
                raise ValueError("project.reopen_project")
            if self.authorization is not None:
                self.authorization(plan)
            branch.execute(self.project, plan, confirmed=True, authorization=self.authorization)
        except Exception as error:
            self.block(error)
            return
        self.accept()
