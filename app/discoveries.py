"""Shared projection of revision-backed discoveries. Never render provider markup."""

import json, re
from html import escape

from .widgets import *
from . import research as r
from .presentation import name, event
from .ordering import fold, aliases
from .graph import years
from .tree import Tree
from .relations import Families

outcomes = dict(
    found="Discovery found|Ontdekking gevonden",
    empty="No results found|Geen resultaten gevonden",
    insufficient="Insufficient evidence|Onvoldoende bewijs",
    conflict="Conflicting evidence|Tegenstrijdig bewijs",
    manual="Manual research required|Handmatig onderzoek nodig",
    unavailable="Source unavailable|Bron niet beschikbaar",
    failed="Research failed|Onderzoek mislukt",
    cancelled="Research cancelled|Onderzoek geannuleerd",
    filtered="Insufficient evidence|Onvoldoende bewijs",
)
statuses = dict(
    Pending="Pending review|Te beoordelen",
    Accepted="Accepted|Aanvaard",
    Rejected="Rejected|Afgewezen",
    Imported="Imported|Geïmporteerd",
    Investigate="Investigate further|Verder onderzoeken",
)
methods = dict(
    index="Open Archives API · index entry retrieved, original not checked|Open Archieven API · indexvermelding opgehaald, origineel niet gecontroleerd",
    search="Open Archives API · search performed|Open Archieven API · zoekopdracht uitgevoerd",
    manual="User supplied · access unverified|Aangeleverd door gebruiker · toegang onbevestigd",
    project="Local project document|Lokaal projectdocument",
    manual_required="Local data only · no automated access|Alleen lokale gegevens · geen automatische toegang",
    local="Local project only|Alleen lokaal project",
    none="No confirmed retrieval|Geen bevestigde opvraging",
)
labels = dict(
    zip(
        r.kinds,
        "Person|Persoon;Father|Vader;Mother|Moeder;Partner;Child|Kind;Sibling|Broer of zus;Birth|Geboorte;Baptism|Doop;Death|Overlijden;Burial|Begrafenis;Occupation|Beroep;Alternative name|Andere naam;Source citation|Bronvermelding;Conflict;Correction|Correctie;Witness|Getuige;Hypothesis|Hypothese".split(
            ";"
        ),
    )
)
classes = dict(
    zip(
        r.classes,
        "Originele historische akte;Transcriptie;Gepubliceerd genealogisch onderzoek;Online stamboom;Onbevestigde secundaire informatie;AI-hypothese".split(
            ";"
        ),
    )
)


def classification(e):
    c = e.get("class", "")
    return t(c + "|" + classes[c]) if c in classes and e.get("text") else "—"


def objective(item):
    from .assistant import goals

    lookup = {x: t(g) for g in goals for x in g.split("|")}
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
    return e.get("url", "")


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

    section("Researched person|Onderzochte persoon")
    line("Name|Naam", name(tree, n))
    if n:
        from .ordering import display

        line(
            "Other names|Andere namen",
            " · ".join(display(a) for a in n.all("NAME")[1:]),
        )
    if n:
        for k in ("BIRT", "DEAT"):
            line(labels[k], event(n, k) or "—")
        for peer, role, _ in families.relatives(n):
            line(
                {
                    "parent": "Parent|Ouder",
                    "partner": "Partner",
                    "child": "Child|Kind",
                    "full sibling": "Full sibling|Volle broer of zus",
                    "half sibling": "Half-sibling|Halfbroer of halfzus",
                    "sibling": labels["sibling"],
                }[role],
                name(tree, peer),
            )
        for f, child in families.links[n]:
            if not child:
                line("Marriage|Huwelijk", event(f, "MARR"))
    html.append('</td><td width="50%">')
    section("Research objective|Onderzoeksdoel")
    line("", objective(item))
    section("Research result|Onderzoeksresultaat")
    description = summary(item)
    if x["kind"] in r.kinds[1:6] and x["value"]:
        description = t(
            "The proposal identifies {person} as a possible relative ({role}).|Het voorstel noemt {person} als mogelijk familielid ({role})."
        ).format(person=x["value"], role=t(labels[x["kind"]]).lower())
    line(outcomes[result], description if not item.get("operationOutcome") else " ")
    line(
        "Unsupported hypothesis|Onbevestigde hypothese"
        if x["kind"] == "hypothesis"
        else "AI interpretation|AI-interpretatie",
        x["interpretation"],
    )
    line("Missing information|Ontbrekende gegevens", x["missing"])
    line("Conflicting evidence|Tegenstrijdig bewijs", x["conflict"])
    line("AI identity assessment|Identiteitsbeoordeling door AI", x["identity"])
    line("Researcher verification|Verificatie onderzoeker", item.get("verification"))
    if n and x["kind"] in r.kinds[:6] and x["value"]:
        hits = r.candidates(tree, x["value"])
        line(
            "Possible matches|Mogelijke overeenkomsten",
            " · ".join(
                name(tree, tree.find(ref)) + " " + birth for ref, _, birth in hits
            ),
        )
    html.append("</td></tr><tr><td>")
    section("Source and evidence|Bron en bewijs")
    line(
        "Selected website · not proof of access|Gekozen website · geen bewijs van toegang",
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
        "Access method|Toegang",
        t(
            methods.get(
                e.get("method"),
                "Earlier entry · access unknown|Oudere invoer · toegang onbekend",
            )
        ),
    )
    if e.get("method") in ("search", "index"):
        line("API access date|Datum API-toegang", e.get("access"))
    line("Source|Bron", source(e))
    line("Research date|Onderzoeksdatum", item.get("researchDate"))
    line("Record URL|Record-URL", record_url(e))
    if e.get("method"):
        line("Repository|Archief", e.get("repository"))
    line("Reference|Referentie", e.get("reference"))
    line("Evidence type|Bewijstype", classification(e))
    line("Excerpt|Fragment", x["quote"] or e.get("text", "")[:600])
    html.append("</td><td>")
    section("Proposed changes|Voorgestelde wijzigingen")
    if item["status"] == "Imported":
        line("Imported|Geïmporteerd", summary(item))
    elif result == "found" and n and not r.duplicate(tree, families, item):
        line(
            "New person and relationship|Nieuwe persoon en relatie"
            if x["kind"] in r.kinds[1:6]
            else "Addition|Toevoeging",
            summary(item),
        )
        line("New source and citation|Nieuwe bron en verwijzing", source(e))
    else:
        if n and result == "found":
            line("", t("Already recorded.|Al geregistreerd."))
        line(
            "",
            t(
                "No genealogical changes proposed.|Geen genealogische wijzigingen voorgesteld."
            ),
        )
    section("Suggested next steps|Aanbevolen vervolgstappen")
    if result == "manual":
        line(
            "",
            t(
                "Search the selected site manually and check the original entry.|Doorzoek de gekozen website handmatig en controleer de originele inschrijving."
            ),
        )
    elif result in ("cancelled", "failed", "unavailable"):
        line(
            "",
            t(
                "Check availability and request settings before trying again.|Controleer beschikbaarheid en instellingen voor een nieuwe poging."
            ),
        )
    elif result == "empty":
        line(
            "",
            t(
                "Try historical spellings or a different archive.|Probeer historische schrijfwijzen of een ander archief."
            ),
        )
    elif x["kind"] == "hypothesis" and x["interpretation"]:
        line("AI suggestion|AI-suggestie", x["interpretation"])
    line(
        "",
        t(
            "Check the original record and verify identity beyond the name.|Controleer het origineel en verifieer de identiteit met meer dan de naam."
            if result == "found"
            else "Provide a cited excerpt before importing.|Voeg een fragment met bronvermelding toe vóór import."
        ),
    )
    return (
        '<table width="100%" cellpadding="7"><tr><td width="50%">'
        + "".join(html)
        + "</td></tr></table>"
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
            t(
                "Search person, objective, source or discovery|Zoek persoon, doel, bron of ontdekking"
            )
        )
        bar.addWidget(self.search, 1)
        self.outcome = combo(
            bar,
            ["All outcomes|Alle uitkomsten"] + list(dict.fromkeys(outcomes.values())),
        )
        self.status = combo(
            bar, ["All reviews|Alle beoordelingen"] + list(statuses.values())
        )
        split = QSplitter(Qt.Vertical)
        box.addWidget(split, 1)
        a = self.table = QTableWidget(0, 8)
        split.addWidget(a)
        a.setHorizontalHeaderLabels(
            [
                t(v)
                for v in [
                    "Person · years|Persoon · jaren",
                    "Objective|Doel",
                    "Discovery|Ontdekking",
                    "Source|Bron",
                    "Research date|Onderzoeksdatum",
                    "Evidence|Bewijs",
                    "Outcome|Uitkomst",
                    "Review|Beoordeling",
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
        self.detail.setStyleSheet(
            "QTextBrowser{border:1px solid #76989b;border-radius:6px;padding:4px}"
        )
        split.addWidget(self.detail)
        split.setSizes([185, 390])
        self.advanced = QCheckBox(
            t("Advanced technical details|Geavanceerde technische details")
        )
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
        self.actions = row(box)
        self.deletions = row(box)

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
                t(outcomes[r.outcome(item)]),
                t(statuses[item["status"]]),
            ]
            if self.outcome.currentIndex() and values[-2] != self.outcome.currentText():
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
                        validation=r.grade(item),
                        checks=[v for v in self.p.results if n and v[1] == n.i],
                    ),
                    ensure_ascii=False,
                    indent=2,
                )
            )
        else:
            self.detail.setPlainText(
                t(
                    "Select a result or adjust the filters.|Selecteer een resultaat of pas de filters aan."
                    if self.rows
                    else "No results yet. Start AI Research to review evidence here.|Nog geen resultaten. Start AI-onderzoek om hier bewijs te beoordelen."
                )
            )

        def valid(x):
            return (
                r.outcome(x) == "found"
                and not r.duplicate(self.tree, self.families, x)
                and bool(self.tree.find(x["target"]))
            )

        editable = len(ids) == 1 and item["status"] != "Imported"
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
