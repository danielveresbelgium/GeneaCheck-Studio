from .widgets import t
from .check import span
import re

severity = [
    "Error|Fout",
    "Warning|Waarschuwing",
    "Missing Information|Ontbrekende informatie",
    "Information|Informatie",
]
states = [
    "Open",
    "Reviewed|Gecontroleerd",
    "Accepted Exception|Aanvaarde uitzondering",
    "Resolved|Opgelost",
]
pages = [
    "Overview|Overzicht",
    "People|Personen",
    "Families",
    "Findings|Bevindingen",
    "Duplicates|Dubbelen",
    "Sources|Bronnen",
    "History|Geschiedenis",
    "Settings|Instellingen",
]
pages.append("Family Tree|Stamboom")
events = dict(
    BIRT="Birth|Geboorte",
    BAPM="Baptism|Doop",
    CHR="Christening|Christelijke doop",
    DEAT="Death|Overlijden",
    BURI="Burial|Begrafenis",
    MARR="Marriage|Huwelijk",
    DIV="Divorce|Scheiding",
    OCCU="Occupation|Beroep",
    RESI="Residence|Woonplaats",
    EVEN="Other event|Andere gebeurtenis",
    EMIG="Emigration|Emigratie",
    IMMI="Immigration|Immigratie",
    ADOP="Adoption|Adoptie",
    CENS="Census|Volkstelling",
    ENGA="Engagement|Verloving",
    MARS="Marriage settlement|Huwelijksvoorwaarden",
    MARB="Marriage banns|Ondertrouw",
    ANUL="Annulment|Nietigverklaring",
    CREM="Cremation|Crematie",
    GRAD="Graduation|Afstuderen",
    NATU="Naturalization|Naturalisatie",
)
roles = {
    "HUSB": "Father / partner|Vader / partner",
    "WIFE": "Mother / partner|Moeder / partner",
    "CHIL": "Child|Kind",
}
pedigrees = {
    "": "Unspecified|Onbekend",
    "BIRTH": "Biological|Biologisch",
    "ADOPTED": "Adopted|Geadopteerd",
    "FOSTER": "Foster|Pleegkind",
    "SEALING": "Sealing|Verzegeling",
    "OTHER": "Other|Anders",
}


def join(items, sep=" · "):
    return sep.join(x for x in items if x)


def name(tree, r):
    if not r:
        return t("Unknown person|Onbekende persoon")
    if r.tag == "INDI":
        from .ordering import display
        return display(r.get("NAME")) or t(
            "Unnamed person|Naamloos persoon"
        )
    if r.tag == "FAM":
        return join(
            [
                name(tree, tree.find(n.value))
                for n in r.kids
                if n.tag in ("HUSB", "WIFE")
            ],
            " & ",
        ) or t("Family without named partners|Gezin zonder bekende partners")
    return (
        r.val("TITL")
        or r.val("NAME")
        or r.value
        or t("Family tree information|Stamboominformatie")
    )


def event(r, k):
    return join(
        [
            join(
                [
                    n.value if n.value != "Y" else "",
                    n.val("TYPE"),
                    n.val("DATE"),
                    n.val("PLAC"),
                ],
                ", ",
            )
            for n in r.all(k)
        ],
        " / ",
    )


def sources(tree, r, tag="SOUR"):
    out = []
    for n in r.walk():
        if n.tag != tag:
            continue
        ref = tree.find(n.value)
        val = name(tree, ref) if ref else n.value
        if tag == "OBJE":
            val = (
                join([x.value for x in (ref or n).walk() if x.tag in ("TITL", "FILE")])
                or val
            )
        if tag == "NOTE" and ref:
            val = ref.value
        if val.startswith("@"):
            val = t("Unlinked item|Niet gekoppeld")
        out.append(
            join(
                [val, n.val("PAGE")]
                + [x.value for x in (ref or n).kids if x.tag in ("CONT", "CONC")]
            )
        )
    return join(dict.fromkeys(out))


def relatives(tree, r):
    data = [[], [], [], []]
    for f in tree.kind("FAM"):
        partners = [f.val(k) for k in ("HUSB", "WIFE")]
        kids = [n.value for n in f.all("CHIL")]
        if r.id in kids:
            for j, x in enumerate(partners):
                if x:
                    data[j].append(name(tree, tree.find(x)))
        if r.id and r.id in partners:
            data[2].extend(
                name(tree, tree.find(x)) for x in partners if x and x != r.id
            )
            data[3].extend(name(tree, tree.find(x)) for x in kids)
    return [join(x, ", ") for x in data]


def facts(tree, r):
    return [
        name(tree, r),
        join(n.value.replace("/", "") for n in r.all("NAME")[1:]),
        event(r, "BIRT"),
        event(r, "DEAT"),
        *relatives(tree, r),
        sources(tree, r),
        sources(tree, r, "NOTE"),
    ]


factlabels = [
    "Name|Naam",
    "Alternative names|Andere namen",
    "Birth & place|Geboorte en plaats",
    "Death & place|Overlijden en plaats",
    "Father|Vader",
    "Mother|Moeder",
    "Partners",
    "Children|Kinderen",
    "Sources|Bronnen",
    "Notes|Notities",
]
explanations = {
    "Repeated family link": "The same person and role are linked more than once. Review both entries before combining annotations.|Dezelfde persoon en rol zijn meermaals gekoppeld. Controleer de toelichtingen voor samenvoeging.",
    "Similar families": "Two families have the same partners. Check dates and children separately.|Twee gezinnen hebben dezelfde partners. Controleer datums en kinderen.",
    "Parent born later": "The recorded parent was born after the child. Check the relationship and both birth dates.|De ouder is later geboren dan het kind. Controleer de relatie en geboortedatums.",
    "Young parent": "The parent appears younger than the minimum age in Settings.|De ouder lijkt jonger dan de ingestelde minimumleeftijd.",
    "Maternal age": "The mother appears older than the limit at childbirth.|De moeder lijkt ouder dan de grens bij de geboorte.",
    "Birth after parental death": "The child was born after the recorded death, beyond the allowed interval.|Het kind is na het overlijden buiten de ingestelde termijn geboren.",
    "Born after death": "The birth comes after the recorded death. Compare both entries with the original sources.|De geboorte ligt na het overlijden. Vergelijk beide datums met de bronnen.",
    "Burial before death": "The burial predates the recorded death. Check both events.|De begrafenis valt voor het overlijden. Controleer beide gebeurtenissen.",
    "High age": "The recorded lifespan exceeds the age limit in Settings.|De levensduur overschrijdt de ingestelde grens.",
    "Marriage before birth": "A partner appears to have married before birth. Check the partner and marriage date.|Een partner lijkt voor de geboorte getrouwd. Controleer de partner en huwelijksdatum.",
    "Marriage after death": "A partner appears to have died before the marriage. Check for a historical exception.|Een partner lijkt voor het huwelijk overleden. Onderzoek de omstandigheden.",
    "Young spouse": "A partner is younger than the marriage age in Settings.|Een partner is jonger dan de ingestelde huwelijksleeftijd.",
    "Divorce before marriage": "The recorded divorce is earlier than the wedding.|De scheiding valt voor het huwelijk.",
    "Possible duplicate": "These names and available birth dates are compatible. Compare the families and sources.|Namen en bekende geboortedatums komen overeen. Vergelijk gezinnen en bronnen.",
    "No citation": "There is no source linked to this entry. Check what supports the information.|Er is geen bron gekoppeld. Zoek bewijs voor deze gegevens.",
    "Missing name": "There is no recorded name. Check the sources for a name.|De naam ontbreekt. Controleer de bronnen.",
    "Conflicting dates": "Separate entries for the same event have incompatible dates.|Er zijn tegenstrijdige datums voor dezelfde gebeurtenis.",
    "Conflicting roles": "A person appears twice or more than one person has the same partner role.|Een persoon of partnerrol komt dubbel voor.",
    "Ancestry cycle": "The chain of parents leads back to the same person. Check each generation.|De ouderreeks komt terug bij dezelfde persoon. Controleer elke generatie.",
    "Missing reciprocal link": "The relationship is listed on one side only. Check the family members.|De relatie staat slechts aan één kant. Controleer de gezinsleden.",
    "Duplicate ID": "Several entries share one reference. Related information may point to the wrong person.|Meerdere vermeldingen delen een verwijzing. Controleer de koppelingen.",
    "Invalid or ambiguous reference": "A link has no unique destination of the expected kind. Check the linked information.|Een koppeling heeft geen uniek doel van het juiste type.",
    "Empty reference": "A link was left empty. Check whether information is missing.|Een koppeling is leeg. Controleer de informatie.",
    "Expected pointer": "A relationship is missing a valid link. Check who belongs in this family.|De relatie heeft geen geldige koppeling. Controleer de gezinsleden.",
    "Check date or calendar manually": "This date could not be compared reliably. Check its wording and calendar.|Controleer schrijfwijze en kalender. Deze datum kon niet betrouwbaar worden vergeleken.",
    "Structure": "The file contains an incorrectly arranged line. Check the original export.|Het bestand bevat een verkeerd geplaatste regel. Controleer de oorspronkelijke export.",
    "Missing HEAD": "The file has no opening information. Check the original export.|Begininformatie ontbreekt. Controleer de export.",
    "Missing TRLR": "The file may be incomplete because its closing line is missing.|De afsluiting ontbreekt. Het bestand is mogelijk onvolledig.",
    "Missing ID": "This entry has no unique reference for linking other entries.|Deze vermelding mist een eigen verwijzing.",
    "Check version": "The file version is missing or unsupported. Check the original export.|De bestandsversie ontbreekt of wordt niet ondersteund.",
}
titles = {
    "Parent born later": "Parent born after child|Ouder geboren na kind",
    "Missing HEAD": "Missing file header|Begin ontbreekt",
    "Missing TRLR": "Missing file ending|Afsluiting ontbreekt",
    "Missing ID": "Unidentified entry|Onbekende vermelding",
    "Duplicate ID": "Shared reference|Dubbele verwijzing",
    "Expected pointer": "Broken family link|Defecte gezinskoppeling",
    "Structure": "File layout issue|Bestandsindeling",
    "No citation": "Missing source|Bron ontbreekt",
    "Missing reciprocal link": "One-sided family link|Eenzijdige gezinskoppeling",
}


def title(item):
    return t(titles.get(item[2].split("|")[0], item[2]))


def related(tree, item):
    level, i, msg, detail, key = item
    r = tree.roots[i]
    group = [r]
    for x in re.findall(r"@[^@\s]+@", detail):
        group.extend(tree.index.get(x, []))
    for f in list(group):
        if f.tag == "FAM":
            focus = detail.split(" → ")
            if len(focus) == 2 and all(tree.find(x) for x in focus):
                continue
            group.extend(
                tree.find(n.value)
                for n in f.kids
                if n.tag in ("HUSB", "WIFE")
                or (
                    n.tag == "CHIL"
                    and not msg.startswith(("Marriage", "Young spouse", "Divorce"))
                )
            )
    return list(dict.fromkeys(n for n in group if n))


def describe(tree, item):
    level, i, msg, detail, key = item
    group = related(tree, item)
    kind = msg.split("|")[0]
    text = t(explanations[kind])
    pair = [tree.find(x) for x in detail.split(" → ")]
    if len(pair) == 2 and all(pair) and kind != "Ancestry cycle":
        a, b = pair
        text += f" {name(tree, a)} ({event(a, 'BIRT') or '—'}) → {name(tree, b)} ({event(b, 'BIRT') or '—'})."
        dates = [
            span(n.get("BIRT").val("DATE"), list(tree.p.settings.values())[-1])
            if n.get("BIRT")
            else None
            for n in pair
        ]
        if all(dates):
            x, y = dates
            if x[0].year > 1 and y[0].year > 1 and max(x[1].year, y[1].year) < 9999:
                low = round((y[0] - x[1]).days / 365.2425, 1)
                high = round((y[1] - x[0]).days / 365.2425, 1)
                text += (
                    " "
                    + t("Estimated parental age|Geschatte ouderleeftijd")
                    + f" ≈ {low:g}"
                    + (f" … {high:g}" if high != low else "")
                    + t(" years.| jaar.")
                )
    elif kind == "Check date or calendar manually":
        text += " " + detail.split("DATE ")[-1]
    elif tree.find(detail):
        text += " " + name(tree, tree.find(detail))
    people = join([name(tree, n) for n in group if n.tag == "INDI"], ", ") or name(
        tree, group[0]
    )
    dates = join(
        [
            join(
                [
                    t(events[k]) + " " + event(n, k)
                    for k in ("BIRT", "DEAT", "BURI", "MARR", "DIV")
                    if event(n, k)
                ]
            )
            for n in group
        ],
        "  /  ",
    )
    return people, text, dates
