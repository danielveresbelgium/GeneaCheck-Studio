# GeneaCheck Studio 1.0.8 · GEDCOM-codering en gecontroleerde volledige export

**Volledige GEDCOM-export.** Kies de volledige stamboom en GED. Het voorbeeld is optioneel. Bekijk de bevindingen en bevestig elke export. Ook levende personen, notities, bronnen en mediapaden gaan mee, ongeacht de privacyinstellingen voor onderzoek. Mediabestanden worden niet gekopieerd. Kies een nieuw lokaal bestand. Annuleren stopt de export. De controle vergelijkt de reconstructie en bevindingen en garandeert geen volledige normconformiteit. Bewaar het oorspronkelijke project en de documentenmap voor de geschiedenis en projectspecifieke informatie.

## Privacy en revisiegeschiedenis behouden

Annuleer een lopend verzoek om een familietak te verwijderen in de MCP-client of in Studio. Zodra de client de MCP-annulering doorgeeft, vervalt het verzoek, ook als het bevestigingsvenster al openstaat. Een time-out in de client garandeert geen ontvangst. Staat het venster nog open, annuleer dan ook in Studio. Er kan al een back-up bestaan. Controleer bij verbindingsverlies rond de bevestiging de projectgeschiedenis. Annuleren draait een opgeslagen revisie niet terug. Gebruik zo nodig Ongedaan maken in Studio. Herhaal een verwijdering nooit automatisch. Begin met een nieuwe analyse en voorvertoning.

Laat contactgegevens uitgeschakeld voor een openbaar rapport. Het filter behoudt geldige ISO-datums en historische perioden zoals 1850-1910. Een expliciete telefoonaanduiding gaat voor. Controleer dubbelzinnige cijferreeksen en vrije tekst vóór het delen. Ook in grote stambomen vergelijkt Studio volledige naamdelen. Een beschermde NN verandert Hannover niet meer. Controleer plaatsen en bronverwijzingen in de voorvertoning. De afzonderlijke keuze om alleen geboortejaren te tonen blijft gelden.

De Markdown-tabellen voor projectbevindingen, validatie, mogelijke duplicaten en werkboeken hebben nu evenveel kolommen in de kop en de scheidingsrij. Regeleinden binnen een cel blijven in die cel. Bestaande projecten behouden hun revisies en gereserveerde identificaties zonder conversie.

## Familietakken en MCP-toegang

Kinderen staan op volgorde van BIRT/DATE. Bij gedeeltelijke datums telt de vroegst mogelijke dag. Onbekende, ongeldige en tegenstrijdige datums komen onderaan. Bij gelijke datums en binnen die laatste groep blijft de CHIL-volgorde behouden. Een doopdatum vervangt geen geboortedatum. De volgorde in het GEDCOM-bestand verandert niet. Grafische exports respecteren afscherming en de keuze om alleen jaren te tonen.

Kies in de MCP-instellingen het project en de client. Sla de toegangsgrens op, kopieer de configuratie, herstart de client en controleer project_info.access_mode. Alleen-lezen is standaard. De onderzoeksmodus staat uitsluitend voorstellen ter beoordeling toe. Het veld writable geeft aan of de server voorstellen kan opslaan. De bewerkingsmodus voegt alleen takverwijdering na lokale bevestiging toe. Een bestaande configuratie met --submit behoudt onderzoekstoegang totdat u een projectbeleid opslaat.

Controleer bij GeneaCheck Research Skill 0.1.2 eerst branch_analyze en branch_preview. Houd hetzelfde project open in Studio en sluit andere dialoogvensters. Na branch_execute controleert u de vergrendelde opties en bevestigt u lokaal binnen 90 seconden na de voorvertoning. Na annulering, verloop of revisiewijziging is een nieuwe voorvertoning nodig. Takverwijdering vereist altijd een geverifieerde back-up, ook als optionele bescherming uitstaat.

De Research Skill 0.1.2 is optioneel en wordt niet meegeleverd. Zie [Unsloth Desktop](docs/mcp/onderzoek-102.md).

## Installeren en bijwerken

### Download en controle

1. Gebruik Windows 11 x64 en installeer de [Microsoft VC++ x64-runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe). Voor lokaal gebruik hebt u geen Python, GPU, account of internet nodig na installatie. Reserveer ruimte voor revisies, documenten en back-ups.
2. Open **Assets** bij de [nieuwste stabiele release](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/latest). Kies `GeneaCheck-Studio-<versie>-Windows-x64-Setup.exe` voor installatie per gebruiker of `GeneaCheck-Studio-<versie>-Windows-x64.zip` voor portable gebruik. Neem ook `SHA256SUMS.txt` van diezelfde release. De broncode is geen Windows-installatiepakket.
3. Voer dit in PowerShell uit en plak het volledige bestandspad zonder aanhalingstekens.

~~~powershell
Get-FileHash -LiteralPath (Read-Host 'Pad naar het gedownloade bestand') -Algorithm SHA256
~~~

Vergelijk alle 64 tekens met de regel voor precies die bestandsnaam. Stop bij een ontbrekende regel, afwijking of twijfel aan de herkomst. Zijn de Windows-bestanden **niet digitaal ondertekend**, controleer dan de herkomst extra zorgvuldig. [Microsoft Defender SmartScreen](https://learn.microsoft.com/windows/apps/package-and-deploy/smartscreen-reputation) kan op basis van de reputatie van bestand en uitgever waarschuwen of een onbekende uitgever tonen. Een overeenkomende hash bewijst de identiteit van de uitgever niet. Laat beveiliging ingeschakeld. Annuleer bij twijfel, een virusmelding of blokkering door uw organisatie.

### Installeren, vervangen en verwijderen

- **Vooraf** — Bewaar projecten, back-ups en media buiten de programmamap. Maak vóór een upgrade een afzonderlijke kopie, ook van gekoppelde documenten. Sluit Studio, CLI en MCP.
- **Installatie** — Start het gecontroleerde installatieprogramma. Gebruik voor upgrades dezelfde map. De snelkoppeling in het startmenu is inbegrepen, de bureaubladsnelkoppeling en **Openen met** voor `.gcs` zijn optioneel. Kies uw standaardapp in Windows.
- **Portable** — Pak de volledige ZIP uit in een nieuwe map. Houd `_internal`, talen en documentatie bij `GeneaCheck.exe` en start dat bestand. Bewaar de vorige map tot u een projectkopie hebt gecontroleerd.
- **Na een wijziging** — Controleer het MCP-pad, herstart de client en vraag `project_info` op. Bij 1.0.8 is geen schemamigratie nodig.
- **Verwijderen** — Koppel eerst de MCP-client los. Kies **Instellingen → Apps → Geïnstalleerde apps → GeneaCheck Studio → Verwijderen** of verwijder bij portable gebruik uitsluitend de uitgepakte programmamap. Controleer apart welke instellingen, sleutels en gegevens u wilt bewaren.

### Updatecontrole

Kies **Help → Controleren op updates** voor stabiele versies en versienotities. **GitHub bij opstarten controleren** staat standaard uit. Na inschakeling ontvangt GitHub bij elke normale start een openbare HTTPS-aanvraag met gewone verbindingsgegevens zoals IP-adres en programmanaam. Studio stuurt geen projectgegevens, volgcodes of telemetrie. Offline kunt u doorwerken. Alleen de handmatige controle toont verbindingsfouten.

Kies Downloaden en controleren en een lokale map. Studio controleert naam, bestandsgrootte en SHA-256. Een hash van dezelfde bron bewijst niet wie de uitgever is. Start het gecontroleerde installatiebestand alleen als u wilt bijwerken. Pak een portable ZIP uit in een nieuwe map. U voert de installatie zelf uit.

## Projectintegriteit

Open een wegwerpkopie en kies **Bestand → Projectintegriteit controleren**. Blader met Vorige en Volgende. Naar onderdeel selecteert waar mogelijk de bijbehorende taak, bewijsregel of het document, of opent het overzicht van voorstellen. Vergelijk historische ID’s en ongeldige verwijzingen met een betrouwbare back-up. Een vermoeden is geen bewijs van schade. Losgekoppelde geschiedenis bewaart eerdere beslissingen. Een lege lijst zegt alleen iets over de uitgevoerde controles.

**JSON opslaan** schrijft de revisie en diagnosecodes naar een nieuw bestand. Kies een lokale privémap buiten cloudsynchronisatie. Verwijzingen kunnen personen herkenbaar maken. Er vindt geen automatisch herstel plaats. Bij een lange geschiedenis kan de controle even duren. Vraag na de upgrade de voorstelsleutels opnieuw op met discovery_list.

## Privacyinstellingen

Open **Privacy en onderzoek** in de instellingen. Bekijk de uitgesloten personen en redenen lokaal, sla de keuze op en herstart MCP. Controleer in `project_info` de waarden `privacy_mode` en `age_threshold`. De keuze geldt voor alle projecten in het Windows-profiel en verandert de GEDCOM-gegevens niet.

* **Strikte privacy** gebruikt geregistreerd overlijden of een onderbouwde begrafenis. Controleer lege DEAT-regels. Ook die tellen als overlijden, tenzij DEAT N dit tegenspreekt.
* **Historisch onderzoek** toont ook vermoedelijk overleden personen. Zelfs de laatst mogelijke geboorte of doop moet de grens halen (standaard 120 jaar, instelbaar van 1 tot 999). Bij alleen een jaartal telt 31 december. Mogelijk levende personen en personen met onbekende status blijven verborgen.
* **Onbeperkt lokaal onderzoek** toont ook levende personen. Een MCP-client kan gegevens doorsturen naar een clouddienst. Gebruik dit alleen met toestemming.

Een leeg Studio-profiel begint in de historische modus. Bestaande profielen zonder keuze starten strikt. Bij onleesbare instellingen geldt de strikte modus. Gebruik voor gevoelige projecten `--privacy strict` en verwijder `--living`. Bij familietakken moeten zowel het opgeslagen privacybeleid als het serverfilter alle betrokken personen toelaten. Controleer vrije tekst afzonderlijk.

Zoek ook op omgekeerde naamvolgorde, roepnamen en alternatieve schrijfwijzen. Controleer bij een voorgestelde ouder eerst het kind. Kies expliciet een bestaande ouder of een nieuwe persoon. Lees bij een geblokkeerde actie de reden naast het voorbeeld.


Open GeneaCheck.exe in de uitgepakte map GeneaCheck. In de boom opent Acties het menu bij de muisaanwijzer. Controleer vóór verwijderen de naam en het GEDCOM-ID. Bij een blokkade geeft het venster het verwijzende record en veld aan. FAMC hoort bij een kind, FAMS bij een partner. Controleer HUSB, WIFE en CHIL aan de gezinskant. Beoordeel een ontbrekende tegenverwijzing eerst in de GEDCOM-editor. Ontkoppel een geldige relatie uitsluitend als u dat zelf wilt. Controleer ook onderzoek en documenten. Bevestig daarna opnieuw. Gebruik Ongedaan maken en Opnieuw voor de revisies.

Zie [Unsloth en projectonderzoek](docs/mcp/onderzoek-102.md).

## Extern onderzoek

Open een lokaal project en raadpleeg de [MCP-handleiding](docs/mcp/README.md). De standaardinstelling laat alleen lezen toe. Met --submit kan een vertrouwde toepassing een voorstel voorleggen. Sluit het project en open het opnieuw na een externe indiening. Selecteer een onderzoeksresultaat en scrol onder het overzicht naar de volledige samenvatting, alle geraadpleegde bronnen, transcripties, tegenstrijdigheden en vervolgstappen. Controleer zelf het origineel. Een afgerond onderzoek kan nog steeds onzeker bewijs opleveren. Alleen de gebruiker mag een voorstel aanvaarden en de import bevestigen. Met Onderzoeksrapport opslaan maakt u een UTF-8-tekstbestand. Bewaar dit vertrouwelijk.

Kies Instellingen → Een AI-client verbinden (MCP). Kies eerst een oefenbestand en laat alle vakjes leeg. Kopieer de configuratie en volg de instructies voor de client. De client start de server. Vraag project_info op en controleer de aantallen.

## Beginnen zonder GEDCOM-bestand

Kies **Nieuw project** op het welkomstscherm, op de werkbalk of in het menu Bestand. Ctrl+N werkt ook. Vul een naam zonder .gcs in en kies een bestaande, beschrijfbare map. Onderzoeker en beschrijving zijn optioneel en blijven in het project. Rond eerst je huidige bewerking af of annuleer die. Het programma controleert de opgeslagen versie en overschrijft geen bestaand project.

Kies **Eerste persoon toevoegen**. Vul de bekende gegevens in en sla ze op. De stamboom opent met deze persoon als startpunt. Voeg ouders, partners of kinderen toe. Zoek een persoon en kies **Als startpunt** om de stamboom vanuit die persoon te bekijken. Gebruik Export en rapporten om een GEDCOM-bestand te maken.

## Back-ups en herstel

Ga naar **Instellingen → Back-ups**. Kies eenmaal per sessie, per kalenderdag (standaard), per week vanaf maandag of uitgeschakeld. De planning werkt zolang het project openstaat. Bewaar 5, 10 (standaard), 20 of 50 geplande kopieën of kies Onbeperkt. Na een geslaagde geplande back-up verdwijnen de oudste overtollige geplande kopieën. Samenvoegen, ontdekkingen importeren, verwijderen en grote groepswijzigingen krijgen standaard een veiligheidskopie. Bij herstel en databasemigratie blijft die verplicht.

Kies **Nu back-up maken** om zelf een kopie te bewaren. Met **Back-upmap openen** vind je de map .gcs.backups. Bewaar elke gedateerde map als geheel. Kies **Back-ups beheren**, selecteer een versie en kies **Back-up herstellen**. Bevestig en geef een nieuwe .gcs-bestandsnaam op. Het huidige project krijgt eerst een veiligheidskopie en blijft intact. De databaserecords en beheerde documenten uit alle versies worden gecontroleerd. Externe koppelingen vereisen de oorspronkelijke bestanden. Bewaar voor oudere .bak-bestanden de originele documentenmap.

Handmatige back-ups, veiligheidskopieën en oude back-ups blijven bewaard totdat je ze selecteert en de verwijdering bevestigt. Bewaar ook kopieën op een ander apparaat. Controleer bij problemen de vrije ruimte, schrijfrechten en beheerde documenten.

Kies de taal bij Instellingen. Open **Vertaalmap**, plaats daar het JSON-bestand en start het programma opnieuw. Ontbrekende vertalingen verschijnen in het Engels.

## Onderzoek beoordelen

Zoek in **Personen** en **Gezinnen** naar **Bennett, Thomas** of **Thomas Bennett**. De schrijfwijze en voorvoegsels volgen de naamvelden in GEDCOM. Namen zonder duidelijke onderverdeling blijven intact. Klik in de stamboom met rechts op een kaart. **Broers en zussen bekijken** vergelijkt de ouders van meerdere gezinnen. Bij onvoldoende informatie blijft de aanduiding algemeen. Dubbelklik om het startpunt te wijzigen. **AI-onderzoek** selecteert de persoon op de kaart.

**Direct gezin** is de beginstand. Met **Alleen selectie** houdt u details van verwanten buiten de aanvraag. Kies **2 generaties** voor grootouders. Controleer het verzendvoorbeeld op afgeschermde personen, ontbrekende gegevens en ongeldige verwijzingen. Namen en notities kunnen levende personen herkenbaar maken. Verstuur privégegevens uitsluitend met toestemming. Onder **Geavanceerde technische details** kunnen de verzonden tekst, het antwoord en bewijs staan. Bescherm ook de reservekopieën.

**Ontdekkingen** en **Onderzoeksvoorstellen** werken op dezelfde manier. Zoek op naam, doel, samenvatting of bron. Klik op een kolomkop om te sorteren. Versleep de rand voor meer ruimte. De uitkomst beschrijft het onderzoek. De beoordeling is uw beslissing. Een streepje betekent dat de datum ontbreekt. Oudere toegangsgegevens blijven onbevestigd.

AGATHA kiezen of de browser starten bewijst geen zoekactie. Voeg zelf een toegestaan fragment, titel, archief, referentie en zo mogelijk een rechtstreekse link toe. Een indexvermelding bij Open Archieven is een aanwijzing. Voer een gecontroleerde transcriptie van de akte afzonderlijk in. Een leeg AI-antwoord zegt niets over het aantal treffers in een archief.

**Afwijzen** bewaart het resultaat. Selecteer regels met Ctrl of Shift en gebruik Delete of de rechtermuisknop. **Onderzoek wissen** omvat alle voorstellen uit dezelfde opgeslagen aanvraag. Oudere voorstellen zonder groepsnummer blijven afzonderlijk. **Afgewezen wissen** en **Alles wissen** gelden ook voor verborgen regels. Controleer het aantal. Personen, relaties, documenten, bronvermeldingen en de invoergeschiedenis blijven behouden. Sluit het venster en kies **Herstel** om de laatste verwijdering ongedaan te maken. Het terugdraaien van een eerdere import is een afzonderlijke handeling. Versies en reservekopieën bewaren verwijderde informatie.


## AI-onderzoeksassistent

1. Start zelf een geschikte lokale server. Kies Instellingen → AI-providers → Toevoegen. Vul de basis-URL met het juiste poortnummer en zo nodig /v1 in. Gebruik voor lokale HTTP 127.0.0.1 en elders HTTPS. Gebruik uitsluitend het sleutelveld voor geheimen. Verbinding testen vraagt de modellenlijst op. Vernieuw de lijst of typ een modelnaam. Stel context, uitvoer en wachttijd in. Sla op en kies desgewenst Als standaard. Bij een ander adres vervalt de oude sleutel. Verwijder een sleutel met Sleutel vergeten en sla op.
2. Bewerk Onderzoeksbronnen. Noteer gebied, periode, toegang en gebruiksrechten. Websites blijven handmatig. Alleen bij Open Archives met https://www.openarchieven.nl en Official API kunt u na bevestiging één historische naam opzoeken. Kies een resultaat om het concept te vervangen. Een index is een aanwijzing. Controleer de originele akte. Zoekopdracht bereidt lokaal termen voor. Open website stuurt geen zoektermen mee.
3. Open via het menu AI-onderzoek de selectie of kies de assistent via de zijbalk. Controleer de persoon. Kies meerdere doelen of een eigen vraag. Controleer het gekozen gezin. De diepte telt verwantschapsstappen, maximaal acht en twaalf personen. Personen zonder duidelijk overlijden of begrafenis blijven standaard buiten de aanvraag. Controleer zelf gevoelige gegevens in vrije tekst, titels, notities en beelden.
4. Plak een toegestaan fragment en vermeld archief, URL, aktenummer, register, pagina en document. Kies het soort bewijs. Open vanuit de documentviewer de actuele transcriptie. Gebruik voor Scriptum Studio tekst in UTF-8 of UTF-16 met BOM. Beperk GEDCOM tot een fragment. Gebruik bij een beeldmodel een scan. Een JPEG-kopie gaat mee. Vergelijk elke lezing met het origineel. De transcriptie blijft behouden.
5. Bevestig gebruiksrechten, sta externe verwerking alleen bewust toe en controleer de selectie en bijlage. Eenmaal versturen start de aanvraag. Annuleren stopt lokaal het wachten. De server kan doorgaan. Verklein bij fouten het fragment of pas het budget aan. Bewaren voor beoordeling maakt een projectversie met het bewijs.
6. Vergelijk bij Ontdekkingen de bron, identiteit en tegenstrijdigheden. Bewerk een voorstel of wijs het af. Noteer bij aanvaarding bewijs naast de naam. Kies bij een kind of partner de rol van de bestaande persoon. Kies voor broer of zus het gedeelde gezin. Laat dit bij andere relaties alleen leeg voor een nieuw gezin. Hypothesen, indexverwijzingen zonder bewijs en tegenstrijdige voorstellen blijven geblokkeerd.
7. Selecteer met Ctrl meerdere aanvaarde voorstellen. Bekijk de toevoegingen met plustekens en controleer dubbelen. Annuleer bij twijfel. Bevestiging maakt één omkeerbare wijziging met nieuwe bronnen. Herstel en Opnieuw werken op de hele groep. Verificatienotities en bronlinks gaan mee in GEDCOM. Fragmenten blijven in project en reservekopieën. Controleer bestanden voor u ze deelt.

## Een gezin uitbreiden

1. Kies **Personen → Persoon toevoegen**. Laat onbekende gegevens leeg. Voorbeelden zijn 1850, ABT 1850 en 1840–1855. Scheid andere namen met puntkomma’s. Vink bestaande bronnen aan. Maak nieuwe bronnen eerst bij Bronnen. Controleer mogelijke dubbele personen voor het opslaan.
2. Selecteer een kaart in de stamboom voor snelknoppen of klik met rechts voor alle acties. Schakel **Suggesties** uit voor een rustig beeld. De knoppen verschijnen niet in de export. Klik op Passend als nieuwe familieleden buiten beeld staan.
3. Open **Ouders toevoegen** en controleer beide tabbladen. Maak per ouder een persoon aan of koppel een bestaande persoon. Kies voor één ouder Vader toevoegen of Moeder toevoegen. Vul een vrije rol in een bestaand gezin of kies Nieuw gezin voor een aparte relatie. Gebruik **Ouderlijk gezin koppelen** voor een bestaand ouderpaar. Controleer de kindrelatie. Een ouder geldt voor alle kinderen in dat gezin.
4. Kies **Echtgenoot toevoegen** of **Partner toevoegen**. Controleer de rol van de gekozen persoon. Vul alleen bij een gedocumenteerd huwelijk een datum of plaats in. Maak voor een volgende verbintenis een apart gezin. Uit elkaar gaan heeft een eigen notitieveld.
5. Gebruik **Kind toevoegen** in de stamboom, in het opgeslagen persoonsformulier of bij Gezinnen. Kies het juiste gezin of maak een gezin met één ouder. Kies voor een broer of zus het gezamenlijke gezin. Selecteer voor een halfbroer of halfzus de gedeelde ouder. Een gezin zonder bekende ouders kan broers en zussen groeperen.
6. Bij **Gezin maken** staat de eerste partner op de vaderpositie en de tweede op de moederpositie. De tweede positie kan open blijven. Begin voor alleen een moeder bij haar kaart en kies Kind toevoegen met de moederrol. Bewerk een bestaand gezin om afzonderlijke leden te wijzigen.

**Relatie verwijderen** maakt de persoon los van het hele gezin. Controleer eerst alle kinderen. **Persoon wissen** verwijdert ook eigen notities en bronvermeldingen. Lees het overzicht en de details. Wijs gekoppeld onderzoek en documenten eerst opnieuw toe. Extra aantekeningen of verwijzingen kunnen de verwijdering blokkeren. Gedeelde bronnen blijven behouden.

Annuleer bij twijfel een waarschuwing of leg uw reden vast in de revisie. Ongedaan maken en opnieuw uitvoeren gelden voor de hele wijziging. Werkmap ondersteunt Excel, CSV en Markdown. De laatste twee bevatten één regel per ingevuld veld. Controleer selectie en privacy. Volledige GEDCOM- en JSON-bestanden bevatten privégegevens.

## Projecten opslaan

Naast de opslagknoppen staan de naam en locatie van het project. Houd de muis boven de locatie voor het volledige pad. Sla concepten eerst in het bewerkingsvenster op. Gewijzigde vermeldingen en transcripties tonen een melding zolang ze niet zijn opgeslagen. Bevestigde wijzigingen worden automatisch vastgelegd.

**Project opslaan** (Ctrl+S) controleert de huidige gegevens op schijf en toont een bevestiging zonder extra geschiedenis of back-up. **Project opslaan als** (Ctrl+Shift+S) opent een zelfstandige .gcs-kopie met geschiedenis, beoordelingen, onderzoek en beheerde documenten. Kies een nieuwe naam. Ontbrekende of gewijzigde documenten kunnen het kopiëren blokkeren, ook als alleen een oudere versie ze gebruikt. Bewaar de map .gcs.documents naast het project. Externe koppelingen blijven naar dezelfde bestanden verwijzen. Eerdere .bak-bestanden blijven bij het origineel.

Kies **Export en rapporten** voor GEDCOM of publicaties. Vernieuw het voorbeeld en kies een nieuwe bestandsnaam. Bestaande bestanden blijven intact.

Kies Settings en daarna Nederlands om van taal te wisselen. Hier kies je ook het thema en de controlegrenzen.

1. Probeer het fictieve voorbeeld of open een GEDCOM-bestand. Kies een nieuwe projectnaam met .gcs. Het origineel blijft intact.
2. De controle start vanzelf. Kies in Overzicht een ernst en open de bevindingen. Filter op persoon, type of status.
3. Open een melding. Vergelijk de datums, plaatsen, leeftijden en bronnen. Een negatieve leeftijd betekent dat de ouder na het kind geboren lijkt te zijn. Controleer het bewijs voordat je iets aanpast. Kies Wijzigingen controleren voor een voorvertoning en sla daarna op.
4. Leg een beoordeling vast met een notitie. Een geaccepteerde uitzondering blijft zichtbaar. Alleen hercontrole kan een melding oplossen. Het statusfilter toont ook opgeloste meldingen.
5. Bewerk personen via de invoervelden. Voorbeelden van datums zijn 1850, MAR 1850, 3 MAR 1850, ABT 1850 en 1850–1855. Behoud onzekere historische formuleringen. In Families kies je op naam een partner of kind. Controleer plaats en datum bij naamgenoten. Kies waar bekend een relatietype. Een opslagactie werkt beide kanten bij. Herstel maakt die hele stap ongedaan.
6. Vergelijk mogelijke dubbelen. Groen betekent gelijk, oranje verschillend en grijs onvolledig. Geen dubbelen en Later beoordelen slaan de keuze direct op. Er wordt niemand samengevoegd.
7. Exporteer de volledige stamboom als GEDCOM. CSV en Markdown bevatten actuele bevindingen. JSON bevat ook de records en instellingen. Kies altijd een nieuwe naam. Media blijven verwijzingen.

Elke bevestigde wijziging maakt een versie. Met Ongedaan maken en Opnieuw uitvoeren ga je tussen versies. Houd schijfruimte in de gaten. Het project en de back-ups bevatten leesbare persoonsgegevens. De optionele geavanceerde editor laat technische wijzigingen toe buiten de begeleide relatiecontrole. Zie USER_GUIDE.md voor de uitgebreide uitleg.


## Stamboom

Selecteer een persoon en kies **Acties → Familietak verwijderen**. De voorvertoning omvat alle generaties, ook ingeklapte takken. De geselecteerde persoon en partners blijven standaard behouden. Controleer na elke optiewijziging welke personen, gezinnen en koppelingen verdwijnen of blijven. Beschermde personen blijven in het project. Annuleren is de standaardkeuze. Bevestig pas na controle. Studio controleert vóór verwijdering een back-up. U kunt de wijziging ongedaan maken en opnieuw uitvoeren.

![Studio 1.0.5 met drie fictieve afstammelingen en beide opties uit](docs/screens/branch-nl.png)

Zoek een naam en kies Als startpunt. Groen geeft het startpunt aan. De rand toont de selectie. Kies het directe gezin, voorouders, nakomelingen of de gecombineerde weergave. Beperk het aantal generaties en kies bij grote bomen een ander startpunt. Er verschijnen maximaal 180 personen tegelijk. Een gedeelde voorouder krijgt één kaart met meerdere verbindingen.

Sleep om te schuiven, zoom met het wiel en kies Passend om alles te zien. Met plus en min klap je een tak open of dicht. Een doorgetrokken groene lijn betekent een geregistreerd huwelijk. Groene stippen tonen een partnerschap zonder vastgelegd huwelijk. Oranje streepjes geven een andere kindrelatie aan. Dubbelklik om te bewerken. Rechtsklik voor acties. Klik op een melding om die te onderzoeken.

## Personen en gezinnen
Maak via Personen een losse persoon aan of voeg bij een geselecteerde persoon een ouder, partner of kind toe. Via Families kun je een nieuw gezin maken. Kies een bestaand gezin wanneer dat van toepassing is. Controleer de ouderrol en het relatietype. Kies Bestaande persoon koppelen als iemand al voorkomt. De melding over een mogelijke overeenkomst blokkeert de invoer niet. Opslaan werkt beide kanten gelijktijdig bij.

## Dubbelen en samenvoegen
Stel via Instellingen de gewichten en ondergrens in. Zet voornaamvarianten per groep op één regel, met spaties ertussen. De gelijkenisscore is geen kansberekening. Ontbrekende gegevens tellen niet mee. Controleer tegenstrijdigheden, bronnen en gezinsleden. Kies Later beoordelen bij twijfel.

1. Start de samenvoeging en vergelijk de personen en hun gezinnen.
2. Kies de te behouden persoon. Kies per verschil A, B, een geverifieerde waarde of waar mogelijk beide gebeurtenissen. Kies bij meerdere verschillen binnen één gebeurtenis steeds dezelfde optie als je beide wilt bewaren.
3. Controleer de voorvertoning, mogelijk verlies, bronnen, betrokken gezinnen en koppelingen. Een bron kan bij een andere datum horen. Bewaar zo nodig beide gebeurtenissen. Bij onduidelijke verwijzingen wordt de samenvoeging geblokkeerd.
4. Vink na controle de bevestiging aan en bevestig de samenvoeging. Standaard wordt eerst een veiligheidskopie gemaakt. Gezinnen blijven afzonderlijk bestaan. Controleer meldingen over vergelijkbare gezinnen.

Selecteer de samenvoeging in Geschiedenis voor de opgeslagen keuzes en oorspronkelijke gegevens. Eén keer Herstel zet beide personen terug, ook na opnieuw openen. Opnieuw herstelt de samengevoegde toestand zolang je na Herstel geen andere wijzigingen hebt opgeslagen.


## Gezinsrelaties
Met het muiswiel wijzig je een gesloten keuzelijst niet meer. Open de lijst om door keuzes te bladeren. Kies bij een herhaalde relatie Dubbele koppeling bekijken. Vergelijk de toelichtingen en bevestig alleen als beide vermeldingen dezelfde rol in hetzelfde gezin betreffen. Bij strijdige informatie stopt de bewerking. Een persoon kan in verschillende gezinnen voorkomen.

## Bronnen en citaties
Kies Bronnen en Nieuwe bron. Vul titel, type, instantie, archief, publicatiegegevens, referentienummer, collectie, register, folio, URL en raadpleegdatum in. Zoek op tekst of filter op type. Selecteer een bron voor het citatieoverzicht. Kies + Citatie en zoek op naam. Selecteer de persoon, het gezin, de naam, het geslacht of de specifieke gebeurtenis. Leg pagina, aktenummer, tekst, notities en bronkwaliteit vast. Een gebeurtenis kan meerdere citaties hebben. Open de vermelding of bewerk de citatie via het overzicht. Gekoppelde bronnen zijn beschermd tegen verwijderen.

Kies Broncontrole voor verbroken verwijzingen, onvolledige citaties, gebeurtenissen zonder bron, vergelijkbare titels en ontbrekende bestanden. Een onderzoeksadvies hoeft geen fout te betekenen.

## Documenten

Bewaar projecten en media op een lokale schijf zonder omleidingen. Studio slaat netwerkbestanden over bij automatische controles en rapporten. ‘Niet gecontroleerd’ betekent dat Studio de locatie niet veilig kon controleren. Als u een bestaand netwerkdocument zelf opent, controleer dan het getoonde pad. Geef alleen voor een vertrouwde locatie eenmalig toestemming. Windows kan u bij de server aanmelden. Gebruik bij twijfel een vertrouwde lokale kopie en koppel die opnieuw. Symbolische koppelingen, junctions en sommige cloudmappen worden geblokkeerd.

Importeer JPG, JPEG, PNG, TIFF, WebP, PDF, TXT of Markdown. Een externe koppeling gebruikt het oorspronkelijke pad. Een beheerde kopie komt in de .gcs.documents-map naast het project. Identieke inhoud wordt herkend via een hash. Koppel het document aan bronnen, personen of gezinnen. Voeg titel, beschrijving, type, datum en onderzoeksnotities toe.

Open de viewer. Sleep om te verschuiven en zoom met het wiel. Draaien verandert alleen de weergave. Gebruik F11 voor volledig scherm. Bij PDF kun je bladeren en de breedte aanpassen. Het transcriptiepaneel toont de tekst naast het document. Importeer TXT of Markdown in UTF-8 of UTF-16 met BOM, bijvoorbeeld uit Scriptum Studio. De tekst wordt toegevoegd. Kies Transcriptie opslaan.

Gebruik Bestand terugvinden voor een verplaatst identiek bestand. Importeer gewijzigde bestanden apart. Verplaats en bewaar het gesloten project samen met de bijbehorende documentenmap, met behoud van beide namen. Externe koppelingen moeten bereikbaar blijven. De nieuwe back-ups bevatten ook de beheerde documenten.

## Onderzoek en export
Koppel een taak aan een persoon, gezin, gebeurtenis, bron, document, citatie of bevinding. Vul prioriteit, status, notities en links in. Aanmaak- en voltooiingsdatums worden automatisch bijgehouden. Zoek op tekst of filter op status.

Leg via Bewijs je beoordeling, motivering, tegenstrijdige informatie, controledatum en notities vast. Een citatie maakt een bewering niet automatisch bevestigd. Controleer koppelingen opnieuw na samenvoegingen of wijziging van de volgorde van gebeurtenissen.

GEDCOM bewaart de stamboom, bronvermeldingen, citaties en bestaande mediaverwijzingen. Andere programma’s kunnen aangepaste archiefvelden negeren. Nieuwe documentkoppelingen, transcripties, beoordelingen, taken en geschiedenis blijven in het project. Bewaar dus altijd het project én de bijbehorende map.


## Export en rapporten
1. Klik op een kolomkop om de volgorde te wijzigen. Voorvoegsels tellen mee bij de achternaam. Naamloze personen staan standaard achteraan. Open eerst Stamboom voor een diagram van de uitgeklapte takken of filter eerst de bevindingen.
2. Kies Export en rapporten, een rapport en het bereik. Familiegeschiedenis ordent feiten per generatie. Losse personen kunnen apart staan. Een bronvermelding bewijst op zichzelf geen feit.
3. Kies taal, titel, auteur, inhoud en pagina-indeling. Gebruik voor grote diagrammen PDF op meerdere vellen of SVG. Kies Word om verder te schrijven, Excel om te filteren of HTML om lokaal te bladeren. Open het HTML-bestand in een browser met JavaScript. Internet is niet nodig.
4. Controleer Privacy. Personen zonder duidelijk bewijs van overlijden worden standaard afgeschermd. Laat ze weg of toon een privélabel. Controleer geboortedata, contactinformatie, notities en documenten. Sommige filters blokkeren alle vrije tekst en afbeeldingen omdat die namen kunnen bevatten. Geef volledige onderzoekstekst alleen vrij voor vertrouwde lezers. Controleer titel, auteur en scans zelf.
5. Vernieuw het voorbeeld en lees de waarschuwingen. PDF en diagrammen tonen de opmaak. Andere voorbeelden vatten de inhoud samen. Kies een nieuwe bestandsnaam. Bewaar veelgebruikte instellingen en controleer de privacy telkens opnieuw.

Volledige stamboomgegevens in GEDCOM en JSON bevatten ook privégegevens. Bewaar voor herstel het project en de documentenmap. Rapporten kunnen delen van het onderzoek bevatten. Er wordt niets automatisch gepubliceerd.

## Duplicaten beoordelen in de ontwikkelversie

Alleen een exact gelijke naam scoort standaard 32 punten, onder de gebruikelijke grens van 38. De score daalt bij exacte geboortedatums die meer dan 30 dagen verschillen, twee volledig verschillende ouderparen of een overlijdensperiode die volledig vóór de andere geboorteperiode ligt. Ontbreken beide bruikbare geboortedatums, dan levert één overeenkomende exacte doopdatum 12 punten op. Exacte doopdatums die meer dan 30 dagen verschillen tellen tegen een overeenkomst bij kinderen met een gedeelde ouder. Deze gewichten zijn instelbaar. Controleer het bewijs vóór het samenvoegen. Eerdere beslissingen blijven bewaard als een paar onder de drempel valt.

Grote personenlijsten zoeken na een korte typauze in stappen. Nieuwe invoer vervangt de lopende zoekopdracht. Wacht op het definitieve aantal voordat u een persoon kiest.

### Werken met grote projecten

Met Annuleren in het voortgangsvenster stopt u een berekening. Studio controleert tussen groepen records of u hebt geannuleerd. Wacht tot het venster sluit. Breekt u de eerste GEDCOM-controle af, dan wordt het doelbestand niet aangemaakt. Is het project al opgeslagen, dan blijft het bestand bij het annuleren van de weergave behouden. Open een geannuleerde lijst opnieuw via de zijbalk. Maak na het annuleren van een Excel-voorbeeld een nieuw voorbeeld voordat u opslaat.

Iedere revisie bevat de volledige GEDCOM-tekst. Bij een notitie of bij het wisselen tussen revisies met dezelfde gegevens en instellingen kan Studio de controles hergebruiken. Zorg voor voldoende vrije ruimte voor volledige revisies en herstelkopieën.

Een overlijden vóór de eigen geboorte bewijst geen gescheiden levensperioden. Bij een gedeeld beroep en register zonder andere positieve aanwijzingen geldt 1,5 maal de aftrek voor alleen een naam. Kandidatenlijsten zijn begrensd. Ook met extra indexen voor exacte datums kunnen bij veelvoorkomende namen dubbels ontbreken.

## Oudere GEDCOM-bestanden

Kies op het beginscherm **Importeren met codering…** als een naam verkeerd verschijnt. Vergelijk het voorbeeld met een bekende spelling. Bevestig alleen als de voorgestelde CHAR-regel bij de bronbytes past. Importeer het origineel opnieuw in een nieuw project om de keuze te herzien. ANSI, CP1252 en WINDOWS-1252 staan hier voor Windows-1252. Zonder declaratie probeert Studio eerst strikt UTF-8. Ook ASCII, GEDCOM ANSEL en UTF-8 of UTF-16 met een bytevolgordemarkering (BOM) zijn mogelijk. De BOM heeft voorrang. Losse accenten en wijzigingen die de codering niet kan weergeven worden geweigerd. Laat oude ANSEL-letters op halve hoogte op hun oorspronkelijke regel staan. Er is geen automatische omzetting naar UTF-8. Kies voor IBMPC alleen Windows-1252 als de bronbytes dat bevestigen. Exports uit The Master Genealogist kunnen verschillen. Controleer namen en plaatsen voordat u gaat bewerken.
