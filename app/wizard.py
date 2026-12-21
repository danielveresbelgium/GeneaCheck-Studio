from .forms import *
from .merge import Plan, display
from .matching import weights, variants, profiles, score
from types import SimpleNamespace
import json


def evidence(tree, people):
    if not hasattr(tree, "profiles"):
        tree.profiles = profiles(tree.p.rs, tree.p.settings)
    pair = [tree.profiles.get(n.i) for n in people]
    if len(pair) != 2 or not all(pair):
        return ""
    v, why = score(*pair, tree.p.settings)
    return (
        t("Similarity|Gelijkenis")
        + f"  {v}/100  ·  "
        + t("Evidence score, not a probability|Bewijsscore, geen kans")
        + "\n"
        + join(t(k) + f" {s:+d}" for k, s in why)
    )


def detail(tree, n):
    rows = facts(tree, n)
    rows.append(
        {
            "M": t("Male|Man"),
            "F": t("Female|Vrouw"),
            "U": t("Unknown|Onbekend"),
            "X": t("Other|Anders"),
        }.get(n.val("SEX"), "")
    )
    rows.extend(event(n, k) for k in events if k not in ("BIRT", "DEAT"))
    rows.append(sources(tree, n, "OBJE"))
    return rows


labels = (
    factlabels
    + ["Sex|Geslacht"]
    + [events[k] for k in events if k not in ("BIRT", "DEAT")]
    + ["Media"]
)


def fieldTitle(k, sub=""):
    return join(
        [
            t(
                events.get(
                    k, {"SEX": "Sex|Geslacht", "NAME": "Name|Naam"}.get(k, "Detail")
                )
            ),
            t({"DATE": "Date|Datum", "PLAC": "Place|Plaats"}.get(sub, "")),
        ]
    )


def clean(v):
    return v.replace("/", "")


class Wizard(QDialog):
    def __init__(self, parent, people):
        super().__init__(parent)
        self.p = parent.p
        self.tree = parent.tree
        self.people = people
        self.plan = Plan(self.p, *[n.id for n in people])
        self.setWindowTitle(t("Merge people|Personen samenvoegen"))
        self.resize(990, 760)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(24, 16, 24, 16)
        self.header = heading(self.box, "")
        self.stack = QStackedWidget()
        self.box.addWidget(self.stack, 1)
        self.error = label(self.box, "", "color:#ce6840;font-weight:600")
        bar = row(self.box)
        button(bar, "Cancel|Annuleren", self.reject)
        bar.addStretch()
        self.prev = button(bar, "Back|Terug", lambda: self.showstep(self.step - 1))
        self.next = primary(bar, "Continue|Verder", self.advance)
        box = self.page()
        heading(box, evidence(self.tree, people))
        grid = QGridLayout()
        box.addLayout(grid)
        a, b = [detail(self.tree, n) for n in people]
        for j, (k, x, y) in enumerate(zip(labels, a, b)):
            if not x and not y:
                continue
            for col, s in enumerate([t(k), x or "—", y or "—"]):
                w = QLabel()
                w.setTextFormat(Qt.PlainText)
                w.setWordWrap(True)
                w.setText(s)
                grid.addWidget(w, j, col)
                if col:
                    w.setStyleSheet(
                        "padding:8px;color:#143243;background:"
                        + (
                            "#dfebed"
                            if not x or not y
                            else "#c4ebde"
                            if x == y
                            else "#ffe0ac"
                        )
                    )
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(2, 1)
        box = self.page()
        heading(box, t("Which person should remain?|Welke persoon blijft behouden?"))
        self.keep = combo(box, ["—"])
        for j, n in enumerate(people):
            self.keep.addItem(
                "AB"[j]
                + "   ·   "
                + name(self.tree, n)
                + "   ·   "
                + event(n, "BIRT")
                + "   "
                + n.id,
                n.id,
            )
        label(
            box,
            t(
                "Other names are retained as alternatives. Both keeps two complete events. Verify dates and places against your sources.|Andere namen blijven als alternatief. Beide bewaart twee volledige gebeurtenissen. Controleer datums en plaatsen."
            ),
        )
        self.fields = {}
        for key, (a, b) in self.plan.fields.items():
            k, sub = key
            g = section(box, fieldTitle(*key))
            bar = row(g)
            c = combo(bar, ["Choose…|Kies…"])
            for j, v in enumerate((a, b)):
                c.addItem("AB"[j] + "   ·   " + clean(v), "AB"[j])
            if k != "SEX":
                c.addItem(t("Preserve both|Beide bewaren"), "both")
            c.addItem(t("Verified value|Geverifieerde waarde"), "manual")
            if k == "SEX":
                w = combo(
                    bar,
                    ["Male|Man", "Female|Vrouw", "Unknown|Onbekend", "Other|Anders"],
                )
            else:
                w = QLineEdit()
                w.setPlaceholderText(
                    t("Enter verified value|Voer gecontroleerde waarde in")
                )
                bar.addWidget(w)
            w.setEnabled(False)
            c.currentIndexChanged.connect(
                lambda _, w=w, c=c: w.setEnabled(c.currentData() == "manual")
            )
            self.fields[key] = (c, w)
        if not self.fields:
            label(
                box,
                t(
                    "No conflicting primary fields were found.|Geen strijdige hoofdvelden gevonden."
                ),
            )
        self.previewBox = self.page()
        box = self.page()
        heading(box, t("Confirm this merge|Samenvoeging bevestigen"))
        self.summary = label(box, "")
        label(
            box,
            t(
                "A complete backup will be made first. The operation creates one revision. Undo restores both people. The original file stays unchanged.|Er komt eerst een volledige back-up. Eén keer Herstel zet beide personen terug. Het origineel blijft intact."
            ),
        )
        self.confirm = QCheckBox(
            t(
                "I reviewed the evidence, changes and potential losses. Merge these people.|Ik heb bewijs, wijzigingen en mogelijk verlies gecontroleerd. Voeg deze personen samen."
            )
        )
        box.addWidget(self.confirm)
        self.confirm.toggled.connect(self.next.setEnabled)
        self.showstep(0)

    def page(self):
        w = QWidget()
        self.stack.addWidget(w)
        return scroll(QVBoxLayout(w))

    def showstep(self, j):
        self.step = j
        self.header.setText(
            f"{j + 1} / 4     "
            + t(
                [
                    "Compare|Vergelijken",
                    "Select information|Gegevens kiezen",
                    "Validate and preview|Controleren en bekijken",
                    "Confirm merge|Bevestigen",
                ][j]
            )
        )
        self.prev.setEnabled(j > 0)
        self.confirm.setChecked(False)
        self.next.setEnabled(j != 3)
        self.next.setText(
            t(
                [
                    "Continue|Verder",
                    "Validate and preview|Controleren",
                    "Continue|Verder",
                    "Confirm merge|Bevestigen",
                ][j]
            )
        )
        self.error.clear()
        self.stack.setCurrentIndex(j)

    def advance(self):
        try:
            if self.step == 1:
                options = {}
                for key, (c, w) in self.fields.items():
                    value = "MFUX"[w.currentIndex()] if key[0] == "SEX" else w.text()
                    options[key] = (
                        c.currentData(),
                        date_input(value) if key[1] == "DATE" else value,
                    )
                self.plan.preview(self.keep.currentData(), options)
                self.preview()
            elif self.step == 3:
                self.plan.commit(self.confirm.isChecked())
                self.accept()
                return
            self.showstep(self.step + 1)
        except (ValueError, OSError) as exc:
            self.error.setText(t(str(exc)))

    def preview(self):
        plan = self.plan
        box = self.previewBox
        while box.count():
            box.takeAt(0).widget().deleteLater()
        tree = Tree(SimpleNamespace(rs=parse(plan.text), settings=self.p.settings))
        r = tree.find(plan.keep)
        summary = (
            name(tree, r)
            + "   ·   "
            + t("Keep |Behouden ")
            + plan.keep
            + t("     Remove |     Verwijderen ")
            + plan.drop
        )
        self.summary.setText(
            summary
            + f"\n{len(plan.updates)} "
            + t("links to update|koppelingen bijgewerkt")
        )
        heading(box, summary)
        label(
            box,
            t("Potential loss · |Mogelijk verlies · ")
            + (
                join(fieldTitle(k, s) + " " + v for k, s, v in plan.loss)
                or t("No primary values omitted|Geen hoofdwaarden weggelaten")
            ),
            "font-weight:600;color:#c07722",
        )
        if plan.loss:
            label(
                box,
                t(
                    "Citations from both records remain. Verify which sources support the chosen dates and places.|Bronnen van beide personen blijven behouden. Controleer welke de gekozen datums en plaatsen ondersteunen."
                ),
            )
        g = section(box, t("Final person|Samengevoegde persoon"))
        for k, v in zip(labels, detail(tree, r)):
            if v:
                label(g, t(k) + "   ·   " + v)
        g = section(box, t("Families and references|Gezinnen en koppelingen"))
        for x in plan.families:
            label(g, name(tree, tree.find(x)) + "   " + x)
        for x, k, a, b in plan.updates:
            owner = tree.find(x)
            label(
                g,
                join(
                    [
                        name(tree, owner) if owner else x,
                        t(roles.get(k, "Link|Koppeling")),
                        x,
                        a + " → " + b,
                    ]
                ),
            )
        g = section(
            box, t("Remaining findings after validation|Resterende bevindingen")
        )
        for item in plan.results:
            label(
                g,
                t(severity[item[0]])
                + " · "
                + title(item)
                + " · "
                + describe(tree, item)[0],
            )
        if not plan.results:
            label(g, t("No findings|Geen bevindingen"))
        g = section(
            box,
            t(
                "Preserved details · technical verification|Bewaarde details · technische controle"
            ),
        )
        raw = QPlainTextEdit(tree.p.rs[r.i].raw())
        raw.setReadOnly(True)
        g.addWidget(raw)


def configure(w):
    d = QDialog(w)
    d.resize(600, 680)
    d.setWindowTitle(t("Duplicate detection|Dubbelen zoeken"))
    layout = QVBoxLayout(d)
    box = scroll(layout)
    p = w.p
    label(
        box,
        t(
            "Higher thresholds show fewer matches. Missing details score zero. Negative evidence lowers the score.|Een hogere grens toont minder paren. Ontbrekende gegevens tellen niet mee. Strijdige gegevens verlagen de score."
        ),
    )
    fields = {}
    for key, v in {
        "threshold": p.settings.get("threshold", 38),
        **(weights | p.settings.get("weights", {})),
    }.items():
        bar = pairrow(
            box,
            t(key)
            if key != "threshold"
            else t("Minimum similarity|Minimale gelijkenis"),
        )
        bar.addStretch()
        spin = QSpinBox()
        spin.setRange(1 if key == "threshold" else 0, 100)
        spin.setValue(v)
        bar.addWidget(spin)
        fields[key] = spin
    label(
        box,
        t(
            "Given-name variants · one group per line, separated by spaces|Naamvarianten · één groep per regel, gescheiden door spaties"
        ),
    )
    words = QPlainTextEdit(p.settings.get("variants", variants))
    box.addWidget(words)
    confirm(d, layout, d.accept)
    if d.exec():
        threshold = fields.pop("threshold").value()
        p.change(
            d.windowTitle(),
            settings=p.settings
            | dict(
                threshold=threshold,
                weights={k: v.value() for k, v in fields.items()},
                variants=words.toPlainText(),
            ),
        )
        w.refresh()


def history(w, id):
    data = json.loads(
        w.p.db.execute("select marks from revisions where id=?", (id,)).fetchone()[0]
    ).get("merge:" + str(id))
    if not data:
        return
    d = QDialog(w)
    d.resize(840, 660)
    d.setWindowTitle(t("Merge history|Samenvoeggeschiedenis"))
    box = QVBoxLayout(d)
    heading(
        box, t("Confirmed merge|Bevestigde samenvoeging") + "   ·   " + data["time"]
    )
    label(
        box,
        data["removed"]
        + " → "
        + data["retained"]
        + "    ·    "
        + str(len(data["updates"]))
        + t(" references updated| koppelingen bijgewerkt"),
    )
    label(box, join([parse(s)[0].label() for s in data["originals"]], " + "))
    label(
        box,
        t("Families affected|Betrokken gezinnen") + "   ·   " + join(data["families"]),
    )
    for k, (mode, value) in data["choices"].items():
        label(box, fieldTitle(*k.split(".")) + "   ·   " + clean(value))
    label(
        box,
        t("Remaining findings|Resterende meldingen")
        + "   ·   "
        + str(len(data["findings"])),
    )
    heading(box, t("Recovery details|Herstelgegevens"))
    raw = QPlainTextEdit(json.dumps(data, ensure_ascii=False, indent=2))
    raw.setReadOnly(True)
    box.addWidget(raw)
    button(box, "Close|Sluiten", d.accept)
    d.exec()
