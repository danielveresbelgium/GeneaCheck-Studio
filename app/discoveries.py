"""Shared projection of revision-backed discoveries. Never render provider markup."""

import json, re
from html import escape

from . import local_files
from .widgets import *
from . import research as r
from .presentation import name, event
from .ordering import fold, aliases
from .graph import years
from .tree import Tree
from .relations import Families

outcomes = dict(
    found="discoveries.discovery_found",
    empty="discoveries.no_results_found",
    insufficient="discoveries.insufficient_evidence",
    conflict="discoveries.conflicting_evidence",
    manual="discoveries.manual_research_required",
    unavailable="discoveries.source_unavailable",
    failed="discoveries.research_failed",
    cancelled="discoveries.research_cancelled",
    filtered="discoveries.insufficient_evidence",
)
statuses = dict(
    Pending="discoveries.pending_review",
    Accepted="discoveries.accepted",
    Rejected="discoveries.rejected",
    Imported="discoveries.imported",
    Investigate="discoveries.investigate_further",
)
methods = dict(
    index="discoveries.open_archives_api_index_entry_retrieved_original",
    search="discoveries.open_archives_api_search_performed",
    manual="discoveries.user_supplied_access_unverified",
    project="discoveries.local_project_document",
    manual_required="discoveries.local_data_only_no_automated_access",
    local="discoveries.local_project_only",
    none="discoveries.no_confirmed_retrieval",
)
labels = dict(
    zip(
        r.kinds,
        "discoveries.person;discoveries.father;discoveries.mother;common.partner;discoveries.child;discoveries.sibling;assistant.birth;assistant.baptism;assistant.death;assistant.burial;discoveries.occupation;discoveries.alternative_name;discoveries.source_citation;common.conflict;discoveries.correction;discoveries.witness;discoveries.hypothesis".split(
            ";"
        ),
    )
)
classes = dict(
    zip(
        r.classes,
        "discoveries.original_historical_record;discoveries.historical_record_transcription;discoveries.published_genealogical_research;discoveries.user_created_online_family_tree;discoveries.unverified_secondary_information;discoveries.ai_generated_hypothesis".split(
            ";"
        ),
    )
)


def classification(e):
    c = e.get("class", "")
    return t(classes[c]) if c in classes and e.get("text") else "—"


def objective(item):
    from .assistant import goals

    from .i18n import legacy

    lookup = {x: t(g) for g in goals for x in (g, *legacy(g).split("|"))}
    return (
        " · ".join(
            filter(
                None,
                [
                    *(lookup.get(v, v) for v in item.get("objectives", [])),
                    item.get("question"),
                ],
            )
        )
        or "—"
    )


def summary(item):
    x = item["claim"]
    if item.get("operationOutcome"):
        return t(outcomes[r.outcome(item)])
    value = " · ".join(
        filter(None, [x["value"].replace("/", ""), x["date"], x["place"]])
    )
    return " — ".join(
        filter(
            None,
            [
                t(labels[x["kind"]]),
                value
                or x["conflict"]
                or x["interpretation"]
                or x["missing"]
                or x["quote"],
            ],
        )
    )


def source(e):
    if e.get("method") in ("search", "index"):
        return e["name"] or "Open Archives"
    if not e.get("method") and e.get("repository") == e["name"]:
        return "—"
    return e["name"] or "—"


def record_url(e):
    if not e.get("method") and e.get("repository"):
        return ""
    from .submission import safe_url

    return e.get("url", "") if safe_url(e.get("url", "")) else ""


DETAIL_LABELS = {
    "export": "submission.export",
    "objective": "submission.objective",
    "summary": "submission.summary",
    "outcome": "submission.outcome",
    "grade": "submission.grade",
    "status_review": "submission.status_review",
    "imported": "submission.imported",
    "provider": "submission.provider",
    "model": "submission.model",
    "client": "submission.client",
    "channel": "submission.channel",
    "submitted": "submission.submitted",
    "revision": "submission.revision",
    "operation": "submission.operation",
    "date": "submission.date",
    "uncertainties": "submission.uncertainties",
    "conflicts": "submission.conflicts",
    "confidence": "submission.confidence",
    "next_steps": "submission.next_steps",
    "evidence": "submission.evidence",
    "consulted": "submission.consulted",
    "name": "submission.name",
    "reference": "submission.reference",
    "text": "submission.text",
    "classification": "submission.classification",
    "access": "submission.access",
    "status": "submission.status",
    "origin": "submission.origin",
    "claim": "submission.claim",
    "kind": "submission.kind",
    "value": "submission.value",
    "place": "submission.place",
    "quote": "submission.quote",
    "identity": "submission.identity",
    "conflict": "submission.conflict",
    "missing": "submission.missing",
    "interpretation": "submission.interpretation",
    "url": "submission.url",
    "open": "submission.open",
    "failed": "submission.failed",
    "yes": "submission.yes",
    "no": "submission.no",
    "other": "submission.other",
}


def details(item):
    from .submission import safe_url

    ext = item.get("external", {})
    status = item["status"]
    if not ext:
        return ""
    html = []

    def add(key, value=""):
        if value is None or value == "":
            return
        label = escape(t(DETAIL_LABELS[key]))
        text = escape(str(value)).replace("\n", "<br>")
        if key == "url" and safe_url(value):
            text = f'<a href="{text}">{text}</a>'
        html.append(f"<p><b>{label}</b><br>{text}</p>")

    add("objective", item.get("question"))
    add("summary", ext.get("summary"))
    add("outcome", ext.get("outcome") or t(outcomes[r.outcome(item)]))
    add("grade", t(r.grade(item)))
    add("status_review", t(statuses["Accepted" if status == "Imported" else status]))
    add("imported", t("submission.yes" if status == "Imported" else "submission.no"))
    add("operation", item.get("operation"))
    for key in "channel provider client model submitted revision date confidence conflicts uncertainties next_steps".split():
        add(key, ext.get(key))
    html.append("<h3>" + t("submission.claim") + "</h3>")
    for key in r.fields:
        add(key, t(labels[item["claim"][key]]) if key == "kind" and item["claim"].get(key) in labels else item["claim"].get(key))
    original = ext.get("submitted_claim") or item.get("original", {})
    if any(v != item["claim"].get(k) for k, v in original.items()):
        html.append("<h3>" + t("submission.original") + "</h3>")
        for key in r.fields:
            add(key, original.get(key))
    for i, src in enumerate([item["evidence"], *ext.get("consulted", [])]):
        title = (
            t("submission.consulted") + " " + str(i) if i else t("submission.evidence")
        )
        html.append("<h3>" + title + "</h3>")
        for (
            key
        ) in "name classification origin status access reference url text".split():
            add(
                key,
                src.get(key) or (src.get("class") if key == "classification" else ""),
            )
    return "".join(html)


def report(tree, families, item):
    n = tree.find(item["target"])
    e, x = item["evidence"], item["claim"]
    result = r.outcome(item)
    html = []

    def section(title):
        html.append(
            "<h3 style='margin-top:10px;margin-bottom:4px'>"
            + escape(t(title))
            + "</h3>"
        )

    def line(title, value):
        if value:
            html.append(
                "<b>"
                + escape(t(title))
                + "</b> &nbsp; "
                + escape(re.sub(r"@[^@\s]+@", "…", value)).replace("\n", "<br>")
                + "<br>"
            )

    section("discoveries.researched_person")
    line("assistant.name", name(tree, n))
    if n:
        from .ordering import display

        line(
            "discoveries.other_names",
            " · ".join(display(a) for a in n.all("NAME")[1:]),
        )
    if n:
        for k in ("BIRT", "DEAT"):
            line(labels[k], event(n, k) or "—")
        for peer, role, _ in families.relatives(n):
            line(
                {
                    "parent": "discoveries.parent",
                    "partner": "Partner",
                    "child": "discoveries.child",
                    "full sibling": "discoveries.full_sibling",
                    "half sibling": "discoveries.half_sibling",
                    "sibling": labels["sibling"],
                }[role],
                name(tree, peer),
            )
        for f, child in families.links[n]:
            if not child:
                line("assistant.marriage", event(f, "MARR"))
    html.append('</td><td width="50%">')
    section("discoveries.research_objective")
    line("", objective(item))
    section("discoveries.research_result")
    description = summary(item)
    if x["kind"] in r.kinds[1:6] and x["value"]:
        description = t(
            "discoveries.the_proposal_identifies_person_as_a_possible"
        ).format(person=x["value"], role=t(labels[x["kind"]]).lower())
    line(
        "submission.claim" if item.get("external") else outcomes[result],
        description if not item.get("operationOutcome") else " ",
    )
    line(
        "discoveries.unsupported_hypothesis"
        if x["kind"] == "hypothesis"
        else "discoveries.ai_interpretation",
        x["interpretation"],
    )
    line("discoveries.missing_information", x["missing"])
    line("discoveries.conflicting_evidence", x["conflict"])
    line("discoveries.ai_identity_assessment", x["identity"])
    line("discoveries.researcher_verification", item.get("verification"))
    if n and x["kind"] in r.kinds[:6] and x["value"]:
        hits = r.candidates(tree, x["value"])
        line(
            "discoveries.possible_matches",
            " · ".join(
                name(tree, tree.find(ref)) + " " + birth for ref, _, birth in hits
            ),
        )
    html.append("</td></tr><tr><td>")
    section("discoveries.source_and_evidence")
    line(
        "discoveries.selected_website_not_proof_of_access",
        " ".join(
            filter(
                None,
                [
                    e.get("selected") or e.get("repository")
                    if not e.get("method")
                    else e.get("selected"),
                    e.get("website"),
                ],
            )
        ),
    )
    line(
        "assistant.access_method",
        t(
            methods.get(
                e.get("method"),
                "discoveries.earlier_entry_access_unknown",
            )
        ),
    )
    if e.get("method") in ("search", "index"):
        line("discoveries.api_access_date", e.get("access"))
    line("discoveries.source", source(e))
    line("discoveries.research_date", item.get("researchDate"))
    line("assistant.record_url", record_url(e))
    if e.get("method"):
        line("assistant.repository", e.get("repository"))
    line("discoveries.reference", e.get("reference"))
    line("discoveries.evidence_type", classification(e))
    line("discoveries.excerpt", x["quote"] or e.get("text", "")[:600])
    html.append("</td><td>")
    section("discoveries.proposed_changes")
    if item["status"] == "Imported":
        line("discoveries.imported", summary(item))
    elif result == "found" and n and not r.review_block(tree, families, item):
        line(
            "review.linked" if item.get("parent_id") else
            "discoveries.new_person_and_relationship"
            if x["kind"] in r.kinds[1:6]
            else "discoveries.addition",
            summary(item),
        )
        line("discoveries.new_source_and_citation", source(e))
    else:
        if n and r.duplicate(tree, families, item):
            line("", t("discoveries.already_recorded"))
        line(
            "",
            t("discoveries.no_genealogical_changes_proposed"),
        )
    section("discoveries.suggested_next_steps")
    if result == "manual":
        line(
            "",
            t("discoveries.search_the_selected_site_manually_and_check"),
        )
    elif result in ("cancelled", "failed", "unavailable"):
        line(
            "",
            t("discoveries.check_availability_and_request_settings_before_trying"),
        )
    elif result == "empty":
        line(
            "",
            t("discoveries.try_historical_spellings_or_a_different_archive"),
        )
    elif x["kind"] == "hypothesis" and x["interpretation"]:
        line("discoveries.ai_suggestion", x["interpretation"])
    line(
        "",
        t(
            "discoveries.check_the_original_record_and_verify_identity"
            if result == "found"
            else "discoveries.provide_a_cited_excerpt_before_importing"
        ),
    )
    return (
        '<table width="100%" cellpadding="7"><tr><td width="50%">'
        + "".join(html)
        + "</td></tr></table>"
        + details(item)
    )


class SortingItem(QTableWidgetItem):
    def __lt__(self, other):
        return fold(self.text()) < fold(other.text())


class Results(QWidget):
    def __init__(self, parent, p):
        super().__init__(parent)
        self.p = p
        box = QVBoxLayout(self)
        box.setContentsMargins(0, 0, 0, 0)
        bar = row(box)
        self.search = QLineEdit()
        self.search.setPlaceholderText(
            t("discoveries.search_person_objective_source_or_discovery")
        )
        bar.addWidget(self.search, 1)
        self.outcome = combo(
            bar,
            ["discoveries.all_outcomes"]
            + list(dict.fromkeys(outcomes.values()))
            + ["submission.other"],
        )
        self.status = combo(bar, ["discoveries.all_reviews"] + list(statuses.values()))
        split = QSplitter(Qt.Vertical)
        box.addWidget(split, 1)
        a = self.table = QTableWidget(0, 8)
        split.addWidget(a)
        a.setHorizontalHeaderLabels(
            [
                t(v)
                for v in [
                    "discoveries.person_years",
                    "discoveries.objective",
                    "discoveries.discovery",
                    "discoveries.source",
                    "discoveries.research_date",
                    "assistant.evidence",
                    "discoveries.outcome",
                    "discoveries.review",
                ]
            ]
        )
        a.setSelectionBehavior(QAbstractItemView.SelectRows)
        a.setSelectionMode(QAbstractItemView.ExtendedSelection)
        a.setEditTriggers(QAbstractItemView.NoEditTriggers)
        a.verticalHeader().hide()
        a.verticalHeader().setDefaultSectionSize(40)
        a.setWordWrap(False)
        for j, size in enumerate([218, 95, 162, 122, 128, 100, 152, 132]):
            a.setColumnWidth(j, size)
        a.sortItems(0, Qt.AscendingOrder)
        a.setHorizontalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.detail = QTextBrowser()
        self.detail.setOpenLinks(False)
        self.detail.anchorClicked.connect(self.open_link)
        self.save_report = QPushButton(t("submission.export"))
        self.save_report.clicked.connect(self.export_report)
        box.addWidget(self.save_report)
        self.detail.setStyleSheet(
            "QTextBrowser{border:1px solid #76989b;border-radius:6px;padding:4px}"
        )
        split.addWidget(self.detail)
        split.setSizes([185, 390])
        self.advanced = QCheckBox(t("discoveries.advanced_technical_details"))
        box.addWidget(self.advanced)
        self.raw = QPlainTextEdit()
        self.raw.setReadOnly(True)
        self.raw.hide()
        split.addWidget(self.raw)
        self.advanced.toggled.connect(self.raw.setVisible)
        self.advanced.toggled.connect(
            lambda on: split.setSizes([160, 220, 200] if on else [185, 390, 0])
        )
        self.search.textChanged.connect(self.refresh)
        for c in (self.outcome, self.status):
            c.currentIndexChanged.connect(self.refresh)
        a.itemSelectionChanged.connect(self.show_row)
        a.currentCellChanged.connect(self.show_row)
        self.buttons = {}
        self.reason = QLabel()
        self.reason.setWordWrap(True)
        box.addWidget(self.reason)
        self.actions = row(box)
        self.deletions = row(box)

    def open_link(self, url):
        from .submission import safe_url
        from PySide6.QtGui import QDesktopServices

        if safe_url(url.toString()):
            prompt = QMessageBox(
                QMessageBox.Question,
                t("submission.url"),
                t("submission.open") + "\n" + url.toString(),
                QMessageBox.Yes | QMessageBox.No,
                self,
            )
            prompt.setTextFormat(Qt.PlainText)
            prompt.setDefaultButton(QMessageBox.No)
            if prompt.exec() == QMessageBox.Yes:
                QDesktopServices.openUrl(url)

    def export_report(self):
        path, _ = QFileDialog.getSaveFileName(
            self, t("submission.export"), "GeneaCheck.txt", "*.txt"
        )
        if path:
            try:
                local_files.local(path)
                if Path(path).suffix.lower() != ".txt":
                    path += ".txt"
                    if local_files.local(path).exists():
                        raise OSError()
                if (
                    (Path(path).exists() and Path(path).stat().st_nlink != 1)
                    or Path(path).is_symlink()
                    or Path(path).resolve() == self.p.path.resolve()
                ):
                    raise OSError()
                Path(path).write_text(self.detail.toPlainText(), encoding="utf8")
            except OSError:
                QMessageBox.warning(self, "GeneaCheck", t("submission.failed"))

    def index(self):
        cell = self.table.item(self.table.currentRow(), 0)
        return (
            cell.data(Qt.UserRole)
            if cell and cell.isSelected()
            else next(iter(self.indices()), -1)
        )

    def indices(self):
        return {
            self.table.item(i.row(), 0).data(Qt.UserRole)
            for i in self.table.selectionModel().selectedRows()
        }

    def refresh(self, *_, focus=None):
        self.tree = Tree(self.p)
        self.families = Families(self.tree)
        self.rows = self.p.marks.get("_discoveries", [])
        a = self.table
        a.blockSignals(True)
        a.setSortingEnabled(False)
        a.setRowCount(0)
        for i, item in enumerate(self.rows):
            n = self.tree.find(item["target"])
            e = item["evidence"]
            values = [
                name(self.tree, n) + ("  " + years(n).replace(" ", "") if n else ""),
                objective(item),
                summary(item),
                source(e),
                item.get("researchDate", "—"),
                classification(e),
                item.get("external", {}).get("outcome") or t(outcomes[r.outcome(item)]),
                t(statuses[item["status"]]),
            ]
            if (
                self.outcome.currentIndex()
                and t(
                    outcomes.get(
                        item.get("external", {}).get("outcome") or r.outcome(item),
                        "submission.other",
                    )
                )
                != self.outcome.currentText()
                and values[-2] != self.outcome.currentText()
            ):
                continue
            if self.status.currentIndex() and values[-1] != self.status.currentText():
                continue
            if fold(self.search.text()) not in fold(
                " ".join(
                    values
                    + [
                        e.get("selected", ""),
                        e.get("reference", ""),
                        *(aliases(n) if n else []),
                    ]
                )
            ):
                continue
            k = a.rowCount()
            a.insertRow(k)
            for j, value in enumerate(values):
                text = re.sub(r"@[^@\s]+@", "…", value)
                cell = SortingItem(text)
                cell.setData(Qt.UserRole, i)
                cell.setToolTip(escape(text))
                a.setItem(k, j, cell)
        a.setSortingEnabled(True)
        a.blockSignals(False)
        if a.rowCount():
            a.setCurrentCell(
                next(
                    (
                        i
                        for i in range(a.rowCount())
                        if a.item(i, 0).data(Qt.UserRole) == focus
                    ),
                    0,
                ),
                0,
            )
        self.show_row()

    def show_row(self, *_):
        ids = self.indices()
        i = self.index()
        item = self.rows[i] if i >= 0 else None
        self.save_report.setEnabled(bool(item))
        self.raw.clear()
        if item:
            self.detail.setHtml(report(self.tree, self.families, item))
            n = self.tree.find(item["target"])
            records = [n] + [f for f, _ in self.families.links[n]] if n else []
            self.raw.setPlainText(
                "".join(l.body + l.end for m in records for l in self.p.rs[m.i])
                + "\n"
                + json.dumps(
                    dict(
                        result=item,
                        validation=t(r.grade(item)),
                        checks=[v for v in self.p.results if n and v[1] == n.i],
                    ),
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            self.detail.setPlainText(
                t(
                    "discoveries.select_a_result_or_adjust_the_filters"
                    if self.rows
                    else "discoveries.no_results_yet_start_ai_research_to"
                )
            )

        def valid(x):
            return not r.review_block(self.tree, self.families, x)

        editable = len(ids) == 1 and item["status"] != "Imported"
        block = r.review_block(self.tree, self.families, item) if editable else "review.one"
        why = t("review.blocked") + " — " + t(block) if block else t("review.preview")
        if editable and block == "review.wrong" and (item["claim"]["date"] or item["claim"]["place"]):
            why += " " + t("review.fields")
        if editable and block != "review.manual" and r.outcome(item) == "manual":
            why += " " + t("review.manual")
        if editable and block == "review.proof":
            why = t("message.insufficient_evidence_or_verification") + " — " + t(block)
        self.reason.setText(why)
        if "accept" in self.buttons:
            self.buttons["accept"].setToolTip(why)
            self.buttons["import"].setToolTip(t("review.preview"))
        for key, b in self.buttons.items():
            b.setEnabled(
                bool(
                    {
                        "accept": editable and valid(item),
                        "edit": editable and not item.get("operationOutcome"),
                        "reject": editable,
                        "open": len(ids) == 1 and record_url(item["evidence"]),
                        "import": ids
                        and all(
                            self.rows[j]["status"] == "Accepted"
                            and valid(self.rows[j])
                            and self.rows[j].get("verification", "").strip()
                            for j in ids
                        ),
                        "selected": ids,
                        "operation": ids
                        and any(self.rows[j].get("operation") for j in ids),
                        "rejected": any(x["status"] == "Rejected" for x in self.rows),
                        "all": self.rows,
                    }[key]
                )
            )
