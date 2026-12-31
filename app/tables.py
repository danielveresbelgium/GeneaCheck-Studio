from .report import *
import csv, html, json, textwrap


def sheets(pub):
    T = pub.t

    def headers(s):
        return [T(x) for x in s.split(";")]

    return [
        (T(name), headers(head), rows)
        for name, head, rows in [
            (
                'nav.people',
                'assistant.name;presentation.alternative_names;forms.sex;assistant.birth;assistant.death;assistant.parents;common.partners;assistant.children',
                [
                    [
                        v["name"],
                        v["aliases"],
                        v["sex"],
                        v["birth"],
                        v["death"],
                        pub.names(v["parents"]),
                        pub.names(v["partners"]),
                        pub.names(v["children"]),
                    ]
                    for v in pub.people.values()
                ],
            ),
            (
                'nav.families',
                'common.partners;assistant.marriage;assistant.children',
                [
                    [f["name"], f["marriage"], pub.names(f["children"])]
                    for f in pub.families.values()
                ],
            ),
            (
                'tables.relationships',
                'assistant.family;tables.role;discoveries.person',
                pub.links,
            ),
            (
                'tables.life_events',
                'common.record;tables.event;assistant.date;assistant.place;assistant.description',
                pub.eventrows,
            ),
            (
                'nav.sources',
                'forms.title;forms.author;assistant.repository;discoveries.reference;forms.publication;archive.notes',
                list(pub.sources.values()),
            ),
            (
                'tables.citations',
                'common.record;tables.claim;discoveries.source;library.page;library.entry;tables.quality',
                pub.cites,
            ),
            (
                'nav.documents',
                'forms.title;common.type;assistant.date;assistant.description;library.transcription',
                [r[:-1] for r in pub.docs],
            ),
            (
                'nav.findings',
                'tables.severity;common.record;tables.issue;tables.explanation;common.status;tables.note',
                pub.findings,
            ),
            (
                'tables.duplicate_candidates',
                'tables.person_a;tables.person_b;common.score;assistant.evidence;tables.decision',
                pub.dupes,
            ),
            (
                'tables.research_tasks',
                'tables.task;common.status;tables.subject;archive.notes',
                pub.tasks,
            ),
            (
                'tables.research_notes',
                'tables.question;tables.assessment;tables.subject;archive.notes',
                pub.notes
                + [
                    [v["name"], "", "", s]
                    for v in pub.people.values()
                    for s in v["notes"]
                ],
            ),
        ]
    ]


def workbook(pub):
    from .work_progress import report
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    alignment = Alignment(wrap_text=True, vertical="center", indent=1)
    heading = Font(name="Calibri", size=11, color="FFFFFF", bold=True)
    body = Font(name="Calibri", size=11, color="183448", bold=False)
    fills = [PatternFill("solid", fgColor=color) for color in ("FFFFFF", "EBF5F4", "087868")]
    book = Workbook()
    book.remove(book.active)
    book.properties.creator = "GeneaCheck Studio"
    for title, header, rows in (
        sheets(pub)[7:9] if pub.o.scope == "filtered" else sheets(pub)
    ):
        ws = book.create_sheet(title)
        ws.freeze_panes = "A2"
        ws.sheet_view.showGridLines = False
        widths = [
            min(
                56,
                max(
                    18,
                    len(key) + 6,
                    max((len(str(r[i])) + 5 for r in rows[:300]), default=0),
                ),
            )
            for i, key in enumerate(header)
        ]
        for col, width in enumerate(widths, 1):
            ws.column_dimensions[get_column_letter(col)].width = width
        for num, row in enumerate([header] + rows, 1):
            if num % 128 == 1:
                report("task.list", num, len(rows) + 1)
            lines = 1
            for col, data in enumerate(row, 1):
                s = str(data)
                if len(s) > 32767:
                    raise ValueError(
                        pub.t(
                            'tables.excel_cell_limit_exceeded_use_a_text'
                        )
                    )
                cell = ws.cell(num, col)
                cell.value = s
                cell.data_type = "s"
                cell.number_format = "@"
                cell.alignment = alignment
                cell.font = heading if num == 1 else body
                cell.fill = fills[2 if num == 1 else num % 2]
                lines = max(
                    lines,
                    sum(
                        max(1, len(textwrap.wrap(x, int((widths[col - 1] - 3) * 0.84))))
                        for x in s.splitlines()
                    ),
                )
            ws.row_dimensions[num].height = min(409, 14 + lines * 17)
        ws.auto_filter.ref = ws.dimensions
    dest = io.BytesIO()
    book.save(dest)
    return dest.getvalue()


def plain(pub, fmt):
    tabs = sheets(pub)
    title, head, rows = tabs[8 if pub.o.kind == "duplicates" else 7]
    if pub.o.kind == "workbook":
        title = pub.t('tables.people_and_families')
        head = [
            pub.t('tables.table'),
            pub.t('tables.entry'),
            pub.t('tables.field'),
            pub.t('assistant.value'),
        ]
        rows = [
            [table, str(i), key, str(value)]
            for table, cols, entries in tabs
            for i, entry in enumerate(entries, 1)
            for key, value in zip(cols, entry)
            if value
        ]
    if fmt == "csv":
        dest = io.StringIO()
        csv.writer(dest).writerows(
            [
                [
                    ("'" + s if s.lstrip().startswith(("=", "+", "-", "@")) else s)
                    for s in row
                ]
                for row in [head] + rows
            ]
        )
        return dest.getvalue().encode("utf-8-sig")
    return markdown(pub.title, head, rows)


def markdown(title, head, rows):
    # Treat project text as data, including Markdown image and link syntax.
    literal = {ord(c): f"&#{ord(c)};" for c in "\\|[]`*_~"}

    def escape(value):
        return (html.escape(str(value)).translate(literal)
                .replace("\r\n", "\n").replace("\r", "\n").replace("\n", "<br>"))

    def line(row):
        if len(row) != len(head):
            raise ValueError("Invalid Markdown row width")
        return "| " + " | ".join(map(escape, row)) + " |"

    lines = ["# " + escape(title), "", line(head), line(["---"] * len(head))]
    lines.extend(line(row) for row in rows)
    return "\n".join(lines).encode("utf-8")


def sections(pub):
    T = pub.t
    o = pub.o
    k = o.kind

    def record(v):
        rows = [
            (T('discoveries.other_names'), v["aliases"]),
            (T('forms.sex'), v["sex"]),
            *v["events"],
        ]
        for key, label in [
            ("parents", 'assistant.parents'),
            ("partners", "Partners"),
            ("children", 'assistant.children'),
        ]:
            if v[key]:
                rows.append((T(label), pub.names(v[key])))
        rows.extend((T('discoveries.source'), s) for s in v["sources"])
        rows.extend((T('tables.note'), s) for s in v["notes"])
        return [(a, b) for a, b in rows if b]

    if k in ("history", "person", "ancestors", "descendants", "family"):
        if k == "family":
            for i, v in pub.families.items():
                yield "section", v["name"], record(v), v["images"]
        gen = object()
        for i in sorted(
            pub.people,
            key=lambda j: abs(pub.levels[j]) if pub.levels.get(j) != None else 99999,
        ):
            if k == "person" and i != o.root:
                continue
            v = pub.people[i]
            if k not in ("person", "family") and pub.levels.get(i) != gen:
                gen = pub.levels.get(i, 0)
                yield (
                    "heading",
                    T('tables.unplaced_records')
                    if gen is None
                    else T('tables.generation') + " " + str(abs(gen) + 1),
                    [],
                    [],
                )
            rows = record(v)
            if k != "family":
                for f in v["families"]:
                    fam = pub.families[f]
                    if i in fam["partners"]:
                        if fam["marriage"]:
                            rows.append(
                                (
                                    T('assistant.marriage'),
                                    combine(fam["name"], fam["marriage"]),
                                )
                            )
                        rows.extend(
                            (T('tables.family_source'), s) for s in fam["sources"]
                        )
            yield "section", v["name"], rows, v["images"]
    tabs = sheets(pub)
    groups = {
        "validation": [7],
        "duplicates": [8],
        "research": [9, 10],
        "sources": [4, 5],
        "history": [9, 10],
        "family": [],
        "person": [],
    }.get(k, [])
    if k in ("history", "family", "person", "ancestors", "descendants") and o.findings:
        groups = groups + [7]
    for j in groups:
        title, headers, rows = tabs[j]
        if not rows:
            continue
        yield "heading", title, [], []
        for row in rows:
            yield (
                "section",
                row[0],
                [(a, b) for a, b in zip(headers[1:], row[1:]) if b],
                [],
            )
    if (
        k in ("documents", "history", "family", "person", "research", "sources")
        and pub.docs
        and (k == "documents" or o.documents or o.transcripts)
    ):
        yield "heading", T('tables.historical_documents'), [], []
        for row in pub.docs:
            yield (
                "section",
                row[0],
                [(a, b) for a, b in zip(tabs[6][1][1:], row[1:5]) if b],
                [(row[0], row[5])] if row[5] else [],
            )
