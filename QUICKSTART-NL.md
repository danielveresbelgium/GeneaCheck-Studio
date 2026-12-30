# Aan de slag met GeneaCheck Studio

## Installeren

Kies de installer of portable ZIP bij de [nieuwste stabiele release](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/latest). Controleer `SHA256SUMS.txt` en lees de [installatiestappen en uitleg over SmartScreen](HANDLEIDING.md#installeren-en-bijwerken). De Windows-bestanden van 1.0.5 zijn niet digitaal ondertekend.

## Privacy vóór onderzoek

Open **Privacy en onderzoek** in de instellingen. Bekijk de uitgesloten personen en redenen lokaal, sla de keuze op en herstart MCP. Controleer in `project_info` de waarden `privacy_mode` en `age_threshold`. De keuze geldt voor alle projecten in het Windows-profiel en verandert de GEDCOM-gegevens niet.

* **Strikte privacy** gebruikt geregistreerd overlijden of een onderbouwde begrafenis. Controleer lege DEAT-regels. Ook die tellen als overlijden, tenzij DEAT N dit tegenspreekt.
* **Historisch onderzoek** toont ook vermoedelijk overleden personen. Zelfs de laatst mogelijke geboorte of doop moet de grens halen (standaard 120 jaar, instelbaar van 1 tot 999). Bij alleen een jaartal telt 31 december. Mogelijk levende personen en personen met onbekende status blijven verborgen.
* **Onbeperkt lokaal onderzoek** toont ook levende personen. Een MCP-client kan gegevens doorsturen naar een clouddienst. Gebruik dit alleen met toestemming.

Een leeg Studio-profiel begint in de historische modus. Bestaande profielen zonder keuze starten strikt. Bij onleesbare instellingen geldt de strikte modus. Gebruik voor gevoelige projecten `--privacy strict` en verwijder `--living`. Bij familietakken moeten zowel het opgeslagen privacybeleid als het serverfilter alle betrokken personen toelaten. Controleer vrije tekst afzonderlijk.

Zoek ook op omgekeerde naamvolgorde, roepnamen en alternatieve schrijfwijzen. Controleer bij een voorgestelde ouder eerst het kind. Kies expliciet een bestaande ouder of een nieuwe persoon. Lees bij een geblokkeerde actie de reden naast het voorbeeld.

## Eerste project

1. Start GeneaCheck Studio. Kies Settings → Language → Nederlands. Bewaar de originele bestanden apart.
2. Kies Nieuw project, vul een naam en lokale map in en voeg de eerste persoon toe. Of kies GEDCOM openen en maak een nieuw .gcs-bestand. Oefen met docs/cli/examples/family.ged.
3. Bewerk namen en datums bij Personen en Gezinnen. Controleer ouders in de Stamboom. Noteer bij Bronnen het archief en de vindplaats en koppel de verwijzing aan het feit.
4. Kies Controleren. Bekijk Bevindingen en Dubbelen. Vergelijk bewijs voordat u iets wijzigt. Gebruik Ongedaan maken en Opnieuw voor afzonderlijke wijzigingen. Sla het project op en open het opnieuw.
5. Lees bij Ontdekkingen het volledige verslag en vergelijk het met de originele akte. Wijs een ongegrond voorstel af of stel de beoordeling uit. Aanvaarden en importeren zijn aparte stappen. Controleer eerst het voorbeeld. AI is optioneel en kan fouten maken.
6. Maak via Instellingen een handmatige back-up. Kies bij Export en rapporten een nieuwe bestandsnaam. GEDCOM bevat niet de volledige projectgeschiedenis of alle beoordelingen.

## Herstel

Sluit na een onderbreking andere sessies. Bewaar de volledige map met alle nevenbestanden. Wacht bij vergrendeling en open het project opnieuw. Verwijder geen journaalbestanden. Kies Instellingen → Back-ups → Back-ups beheren. Controleer de kopie en herstel onder een nieuwe naam. Controleer personen, bronnen, geschiedenis en documenten. Bewaar het origineel, de beveiligingskopie en gekoppelde bestanden apart. Als het project niet meer opent, bewaar dan alle bestanden en vraag hulp.

Via Instellingen → Een AI-client verbinden (MCP) kunt u een testkopie kiezen. Laat de vakjes leeg voor beperkte leestoegang. De client start de server. Een clouddienst kan persoonsgegevens ontvangen. Zie de [handleiding](HANDLEIDING.md).
