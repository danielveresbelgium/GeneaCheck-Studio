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
        t('wizard.similarity')
        + f"  {v}/100  ·  "
        + t('wizard.evidence_score_not_a_probability')
        + "\n"
        + join(t(k) + f" {s:+d}" for k, s in why)
    )


def detail(tree, n):
    rows = facts(tree, n)
    rows.append(
        {
            "M": t('forms.male'),
            "F": t('forms.female'),
            "U": t('forms.unknown'),
            "X": t('forms.other'),
        }.get(n.val("SEX"), "")
    )
    rows.extend(event(n, k) for k in events if k not in ("BIRT", "DEAT"))
    rows.append(sources(tree, n, "OBJE"))
    return rows


labels = (
    factlabels
    + ['forms.sex']
    + [events[k] for k in events if k not in ("BIRT", "DEAT")]
    + ["Media"]
)


def fieldTitle(k, sub=""):
    return join(
        [
            t(
                events.get(
                    k, {"SEX": 'forms.sex', "NAME": 'assistant.name'}.get(k, "Detail")
                )
            ),
            t({"DATE": 'assistant.date', "PLAC": 'assistant.place'}.get(sub, "")),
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
        self.setWindowTitle(t('wizard.merge_people'))
        self.resize(990, 760)
        self.box = QVBoxLayout(self)
        self.box.setContentsMargins(24, 16, 24, 16)
        self.header = heading(self.box, "")
        self.stack = QStackedWidget()
        self.box.addWidget(self.stack, 1)
        self.error = label(self.box, "", "color:#ce6840;font-weight:600")
        bar = row(self.box)
        button(bar, 'assistant.cancel', self.reject)
        bar.addStretch()
        self.prev = button(bar, 'wizard.back', lambda: self.showstep(self.step - 1))
        self.next = primary(bar, 'wizard.continue', self.advance)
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
        heading(box, t('wizard.which_person_should_remain'))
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
                'wizard.other_names_are_retained_as_alternatives_both'
            ),
        )
        self.fields = {}
        for key, (a, b) in self.plan.fields.items():
            k, sub = key
            g = section(box, fieldTitle(*key))
            bar = row(g)
            c = combo(bar, ['wizard.choose'])
            for j, v in enumerate((a, b)):
                c.addItem("AB"[j] + "   ·   " + clean(v), "AB"[j])
            if k != "SEX":
                c.addItem(t('wizard.preserve_both'), "both")
            c.addItem(t('wizard.verified_value'), "manual")
            if k == "SEX":
                w = combo(
                    bar,
                    ['forms.male', 'forms.female', 'forms.unknown', 'forms.other'],
                )
            else:
                w = QLineEdit()
                w.setPlaceholderText(
                    t('wizard.enter_verified_value')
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
                    'wizard.no_conflicting_primary_fields_were_found'
                ),
            )
        self.previewBox = self.page()
        box = self.page()
        heading(box, t('wizard.confirm_this_merge'))
        self.summary = label(box, "")
        label(
            box,
            t(
                'wizard.a_complete_backup_will_be_made_first'
            ),
        )
        self.confirm = QCheckBox(
            t(
                'wizard.i_reviewed_the_evidence_changes_and_potential'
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
                    'ui.compare',
                    'wizard.select_information',
                    'wizard.validate_and_preview_alt',
                    'wizard.confirm_merge',
                ][j]
            )
        )
        self.prev.setEnabled(j > 0)
        self.confirm.setChecked(False)
        self.next.setEnabled(j != 3)
        self.next.setText(
            t(
                [
                    'wizard.continue',
                    'wizard.validate_and_preview',
                    'wizard.continue',
                    'wizard.confirm_merge',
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
            + t('wizard.keep')
            + plan.keep
            + t('wizard.remove')
            + plan.drop
        )
        self.summary.setText(
            summary
            + f"\n{len(plan.updates)} "
            + t('wizard.links_to_update')
        )
        heading(box, summary)
        label(
            box,
            t('wizard.potential_loss')
            + (
                join(fieldTitle(k, s) + " " + v for k, s, v in plan.loss)
                or t('wizard.no_primary_values_omitted')
            ),
            "font-weight:600;color:#c07722",
        )
        if plan.loss:
            label(
                box,
                t(
                    'wizard.citations_from_both_records_remain_verify_which'
                ),
            )
        g = section(box, t('wizard.final_person'))
        for k, v in zip(labels, detail(tree, r)):
            if v:
                label(g, t(k) + "   ·   " + v)
        g = section(box, t('wizard.families_and_references'))
        for x in plan.families:
            label(g, name(tree, tree.find(x)) + "   " + x)
        for x, k, a, b in plan.updates:
            owner = tree.find(x)
            label(
                g,
                join(
                    [
                        name(tree, owner) if owner else x,
                        t(roles.get(k, 'wizard.link')),
                        x,
                        a + " → " + b,
                    ]
                ),
            )
        g = section(
            box, t('wizard.remaining_findings_after_validation')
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
            label(g, t('wizard.no_findings'))
        g = section(
            box,
            t(
                'wizard.preserved_details_technical_verification'
            ),
        )
        raw = QPlainTextEdit(tree.p.rs[r.i].raw())
        raw.setReadOnly(True)
        g.addWidget(raw)


def configure(w):
    d = QDialog(w)
    d.resize(600, 680)
    d.setWindowTitle(t('ui.duplicate_detection'))
    layout = QVBoxLayout(d)
    box = scroll(layout)
    p = w.p
    label(
        box,
        t(
            'wizard.higher_thresholds_show_fewer_matches_missing_details'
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
            else t('wizard.minimum_similarity'),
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
            'wizard.given_name_variants_one_group_per_line'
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
    d.setWindowTitle(t('wizard.merge_history'))
    box = QVBoxLayout(d)
    heading(
        box, t('wizard.confirmed_merge') + "   ·   " + data["time"]
    )
    label(
        box,
        data["removed"]
        + " → "
        + data["retained"]
        + "    ·    "
        + str(len(data["updates"]))
        + t('wizard.references_updated'),
    )
    label(box, join([parse(s)[0].label() for s in data["originals"]], " + "))
    label(
        box,
        t('wizard.families_affected') + "   ·   " + join(data["families"]),
    )
    for k, (mode, value) in data["choices"].items():
        label(box, fieldTitle(*k.split(".")) + "   ·   " + clean(value))
    label(
        box,
        t('wizard.remaining_findings')
        + "   ·   "
        + str(len(data["findings"])),
    )
    heading(box, t('wizard.recovery_details'))
    raw = QPlainTextEdit(json.dumps(data, ensure_ascii=False, indent=2))
    raw.setReadOnly(True)
    box.addWidget(raw)
    button(box, 'assistant.close', d.accept)
    d.exec()
