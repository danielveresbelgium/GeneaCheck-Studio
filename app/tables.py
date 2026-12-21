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
                "People|Personen",
                "Name|Naam;Alternative names|Andere namen;Sex|Geslacht;Birth|Geboorte;Death|Overlijden;Parents|Ouders;Partners;Children|Kinderen",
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
                "Families|Gezinnen",
                "Partners;Marriage|Huwelijk;Children|Kinderen",
                [
                    [f["name"], f["marriage"], pub.names(f["children"])]
                    for f in pub.families.values()
                ],
            ),
            (
                "Relationships|Relaties",
                "Family|Gezin;Role|Rol;Person|Persoon",
                pub.links,
            ),
            (
                "Life Events|Gebeurtenissen",
                "Record;Event|Gebeurtenis;Date|Datum;Place|Plaats;Description|Beschrijving",
                pub.eventrows,
            ),
            (
                "Sources|Bronnen",
                "Title|Titel;Author|Auteur;Repository|Archief;Reference|Referentie;Publication|Publicatie;Notes|Notities",
                list(pub.sources.values()),
            ),
            (
                "Citations|Citaties",
                "Record;Claim|Bewering;Source|Bron;Page|Pagina;Entry|Nummer;Quality|Kwaliteit",
                pub.cites,
            ),
            (
                "Documents|Documenten",
                "Title|Titel;Type;Date|Datum;Description|Beschrijving;Transcription|Transcriptie",
                [r[:-1] for r in pub.docs],
            ),
            (
                "Findings|Bevindingen",
                "Severity|Ernst;Record;Issue|Probleem;Explanation|Uitleg;Status;Note|Notitie",
                pub.findings,
            ),
            (
                "Duplicate Candidates|Mogelijke dubbelen",
                "Person A|Persoon A;Person B|Persoon B;Score;Evidence|Bewijs;Decision|Beslissing",
                pub.dupes,
            ),
            (
                "Research Tasks|Onderzoekstaken",
                "Task|Taak;Status;Subject|Onderwerp;Notes|Notities",
                pub.tasks,
            ),
            (
                "Research Notes|Onderzoeksnotities",
                "Question|Vraag;Assessment|Beoordeling;Subject|Onderwerp;Notes|Notities",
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
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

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
            lines = 1
            for col, data in enumerate(row, 1):
                s = str(data)
                if len(s) > 32767:
                    raise ValueError(
                        pub.t(
                            "Excel cell limit exceeded. Use a text report.|Excel-cellimiet overschreden. Gebruik een tekstrapport."
                        )
                    )
                cell = ws.cell(num, col)
                cell.value = s
                cell.data_type = "s"
                cell.number_format = "@"
                cell.alignment = Alignment(wrap_text=True, vertical="center", indent=1)
                cell.font = Font(
                    name="Calibri",
                    size=11,
                    color="FFFFFF" if num == 1 else "183448",
                    bold=num == 1,
                )
                cell.fill = PatternFill(
                    "solid",
                    fgColor="087868" if num == 1 else "EBF5F4" if num % 2 else "FFFFFF",
                )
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
        title = pub.t("People and families|Personen en gezinnen")
        head = [
            pub.t("Table|Tabel"),
            pub.t("Entry|Vermelding"),
            pub.t("Field|Veld"),
            pub.t("Value|Waarde"),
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
    esc = lambda s: html.escape(s).replace("|", "&#124;").replace("\n", "<br>")
    return (
        "# "
        + esc(pub.title)
        + "\n\n"
        + "\n".join(
            "| " + " | ".join(map(esc, r)) + " |"
            for r in [head, ["---"] * len(head)] + rows
        )
    ).encode()


def sections(pub):
    T = pub.t
    o = pub.o
    k = o.kind

    def record(v):
        rows = [
            (T("Other names|Andere namen"), v["aliases"]),
            (T("Sex|Geslacht"), v["sex"]),
            *v["events"],
        ]
        for key, label in [
            ("parents", "Parents|Ouders"),
            ("partners", "Partners"),
            ("children", "Children|Kinderen"),
        ]:
            if v[key]:
                rows.append((T(label), pub.names(v[key])))
        rows.extend((T("Source|Bron"), s) for s in v["sources"])
        rows.extend((T("Note|Notitie"), s) for s in v["notes"])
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
                    T("Unplaced records|Niet ingedeelde vermeldingen")
                    if gen is None
                    else T("Generation|Generatie") + " " + str(abs(gen) + 1),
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
                                    T("Marriage|Huwelijk"),
                                    combine(fam["name"], fam["marriage"]),
                                )
                            )
                        rows.extend(
                            (T("Family source|Gezinsbron"), s) for s in fam["sources"]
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
        yield "heading", T("Historical documents|Historische documenten"), [], []
        for row in pub.docs:
            yield (
                "section",
                row[0],
                [(a, b) for a, b in zip(tabs[6][1][1:], row[1:5]) if b],
                [(row[0], row[5])] if row[5] else [],
            )
