# GeneaCheck Studio 1.0.7 · Namesakes and large family trees

Thank you to Tom (@tomvercauteren77-cmd) for the examples of people sharing a name in [#15](https://github.com/danielveresbelgium/GeneaCheck-Studio/issues/15) and for measuring and documenting window freezes in [#16](https://github.com/danielveresbelgium/GeneaCheck-Studio/issues/16).

* Studio and MCP use dates and family relationships to distinguish people who share a name. MCP considers only visible records. Existing review decisions are preserved. Review each suggestion before merging people.
* Large lists display rows on demand. Searches run in batches. Supported background tasks show progress and let you cancel. Wait for the task to stop before continuing.
* Some operations can still pause the window on large trees. Each revision stores the complete GEDCOM text.

Back up your projects before upgrading. Verify your download against SHA256SUMS.txt. Install the Microsoft Visual C++ x64 runtime separately. Use the Windows x64 installer or extract the portable ZIP into a new folder. The executables are unsigned. Source code is available in the separate Source.zip archive.

## GeneaCheck Studio 1.0.7 · Naamgenoten en grote stambomen

Dank aan Tom (@tomvercauteren77-cmd) voor de voorbeelden van naamgenoten in [#15](https://github.com/danielveresbelgium/GeneaCheck-Studio/issues/15) en de metingen en beschrijving van vastlopende vensters in [#16](https://github.com/danielveresbelgium/GeneaCheck-Studio/issues/16).

* Studio en MCP wegen datums en familieverbanden mee om naamgenoten beter te onderscheiden. MCP gebruikt alleen zichtbare gegevens. Eerdere beoordelingen blijven bewaard. Controleer elk voorstel voordat je personen samenvoegt.
* Grote lijsten tonen de benodigde rijen op aanvraag. Zoeken gebeurt in stappen. Bij ondersteunde achtergrondtaken kun je de voortgang volgen en annuleren. Wacht tot de taak gestopt is voordat je verder werkt.
* Sommige bewerkingen kunnen bij grote stambomen nog tijdelijk het venster blokkeren. Elke revisie bewaart de volledige GEDCOM-tekst.

Maak vóór de upgrade een reservekopie. Controleer de download met SHA256SUMS.txt. Installeer de Microsoft Visual C++ x64-runtime afzonderlijk. Gebruik de Windows x64-installer of pak de draagbare ZIP uit in een nieuwe map. De programma’s zijn niet digitaal ondertekend. De broncode staat in de afzonderlijke Source.zip.

## SHA256

~~~text
d3fa97d476abfef40812be235bfdede3143eaee4fac6abd790665fd3917ffc99  GeneaCheck-Studio-1.0.7-Source.zip
2f6c963208efc40666977ae17fbe9b4fd32723564fb43bc8fa6c5f5b084ccf61  GeneaCheck-Studio-1.0.7-Windows-x64.zip
431a1c9eeea1dd559d9d2145d798a15e0823308c080ecd0e7dfcac8ad3adae59  GeneaCheck-Studio-1.0.7-Windows-x64-Setup.exe
~~~

[Download all four release files](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/tag/v1.0.7) · SHA256SUMS.txt

# GeneaCheck Studio 1.0.6 – Security, Privacy & Reliability Update

Studio now checks file locations before automatic document and media access. Opening a supported network document requires explicit approval each time. Use local copies for reports and backups. We thank the independent reviewer for reporting this privately.

Thank you to @tomvercauteren77-cmd for reporting all eight findings in [issue #14](https://github.com/danielveresbelgium/GeneaCheck-Studio/issues/14).

This maintenance release addresses [issue #14](https://github.com/danielveresbelgium/GeneaCheck-Studio/issues/14). Pending MCP deletions can be withdrawn during local review. A committed deletion still requires Undo. Check history after a lost response and never retry automatically. Local confirmation, protective backup and the 90-second preview limit remain mandatory.

Reports retain places and citations across the former name limit. Short names no longer replace parts of other words. Review date-like phone numbers and free text before sharing. Markdown exports have consistent table widths. Ordinary edits reuse previously checked IDs without changing the project format. The MCP schemas remain compatible with Research Skill 0.1.2.

The Windows files are unsigned. Verify SHA256SUMS.txt before installation. Keep a project backup before upgrading.

Windows x64 and source files

- GeneaCheck-Studio-1.0.6-Windows-x64-Setup.exe
- GeneaCheck-Studio-1.0.6-Windows-x64.zip
- GeneaCheck-Studio-1.0.6-Source.zip
- SHA256SUMS.txt

# 1.0.5 · Family Branch Management & AI Integration Update

* #1 — Children in the family tree and chart exports follow birth order. Partial dates use the earliest date. Ties keep CHIL order. Unknown, invalid and conflicting dates come last. Baptisms are excluded. The GEDCOM order stays intact.
* #3 — Review a family branch before deletion. Including the selected person or partners is optional. Shared relatives are protected. Studio verifies a backup, commits one revision and supports Undo and Redo.
* #3 — Choose Read-only, Research Mode or Edit Mode per project. Edit adds only a locally confirmed branch request. Connect Unsloth Desktop with the generated command. GeneaCheck Research Skill 0.1.2 supports the workflow.

[Release assets for 1.0.5](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/tag/v1.0.5) · [Latest stable release](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/latest)

- `GeneaCheck-Studio-1.0.5-Windows-x64-Setup.exe` for per-user installation
- `GeneaCheck-Studio-1.0.5-Windows-x64.zip` for portable use
- `GeneaCheck-Studio-1.0.5-Source.zip` for the source bundle
- `SHA256SUMS.txt` for SHA-256 verification of all three files

The Windows files are unsigned. Review [SmartScreen and installation](USER_GUIDE.md#installation-and-updates) or [installeren en bijwerken](HANDLEIDING.md#installeren-en-bijwerken). Research Skill 0.1.2 is a separate companion.

Close Studio, CLI and MCP before upgrading. Projects need no schema migration. Save Read-only explicitly to revoke legacy --submit access. Restart clients and check project_info. See [permissions](docs/mcp/configuration.md).

# 1.0.4 · Data Integrity & Safety Update

Previous release. No schema migration.


* #12 — Add per-user Windows setup and optional .gcs Open with registration.
* #13 — Check official stable releases, view notes and verify requested downloads. No unattended installation.
* #11 — Inspect project integrity from File and export local JSON. Bundle tzdata for Windows.

* #10 — Reject removal of records that still have GEDCOM pointers, including shared notes and media.
* #9 — Recheck chronology by owner after record shifts. Missing dates do not prove a conflict was resolved.
* #8 — Archive resolved notes by finding detail and carry related research tasks across record shifts.
* #7 — Use individual discovery IDs across list changes and history forks. Refresh legacy handles from discovery_list.
* #6 — Track linked events and citations in revision metadata. Preserve unlinked history and flag suspected legacy shifts in the read-only audit.
* #5 — Reserve retired cross-references across revisions and history forks. Check discovery bindings at review and import. Add a read-only identity audit for legacy projects.
* #4 — Preserve review notes, decisions and pair annotations when unrelated records shift. Match findings by record, severity, message and detail. Reject ambiguous transfers. Existing projects are not automatically repaired.

Open a disposable project copy and choose **File → Check project integrity**. Use Previous and Next to inspect results. Go to section selects the owning task, evidence or document when available, or opens the discoveries workspace. Historical IDs and broken pointers are shown for comparison only. Compare the indicated revision with a trusted backup. A suspicion is not proof of damage. Detached history preserves past decisions. No findings means only that these checks found none.

**Save JSON** writes the revision and diagnostic codes to a new file. Pick a private local folder outside cloud sync. References may identify people. No automatic repairs. For large histories allow time for the scan. See [diagnostic coverage](docs/identity.md). Refresh discovery handles using discovery_list after upgrading.

# GeneaCheck Studio 1.0.3

Changes since 1.0.2 for Windows 11 x64. Before reconnecting an MCP client, review the profile and startup flags below.

## Privacy and research

Open **Privacy & Research** in Studio settings. Choose a mode, inspect excluded people and reasons locally, then save. Restart MCP and check `project_info` for `privacy_mode` and `age_threshold`. The Windows profile stores this choice across projects. It does not change GEDCOM records.

* **Strict privacy** (`strict`) requires recorded death or qualifying burial evidence. Check empty DEAT tags, which count as death unless contradicted by DEAT N.
* **Historical research** (`historical`) also admits presumed deaths. The latest possible birth, baptism or christening must be at least 120 years ago by default (adjustable from 1 to 999). For a year alone, count from December 31. Unknown and potentially living people stay hidden.
* **Unrestricted local research** (`unrestricted`) includes living and unknown people. An MCP host can forward results to cloud services. Use only with permission and a trusted client.

First launch with empty Studio settings initializes historical mode. Existing profiles without a policy start in strict mode. Missing or invalid settings fall back to strict when read. Pin `--privacy strict` for sensitive projects and remove legacy `--living`, which always wins. Review free text separately because partial names and indirect clues can remain.

The shared Core policy classifies people as deceased, presumed deceased, potentially living or unknown. Studio shows ambiguous IDs and exclusions locally. Filtered queries limit family members, citations, sources, validation results, discoveries and research context. Matching hidden names and IDs are masked in returned text. This is a safeguard, not guaranteed anonymization. Report exports retain separate masking controls and use strict classification when research is unrestricted.

MCP accepts `--privacy strict`, `--privacy historical` or `--privacy unrestricted` for one process. With no override it reads the saved profile at startup. The legacy `--living` switch remains equivalent to unrestricted access even alongside an explicit mode. Report and submission permissions remain independent. CLI project info exposes the policy. The CLI accepts `--local-full` for local inspection outside the research command group.

## Finding people and reviewing parents

* Search recognizes reversed and reordered names, GEDCOM separators, alternate names, nicknames, textual aliases, phonetic forms, transliterations and translations. Exact and token matches precede optional approximate matches. Fuzzy matching limits variation to one word. Search ranks visible results before paging. Studio also finds families through member names.
* When reviewing a proposed mother or father, confirm the child and choose an existing person or create a new one. Changing the child clears the family selection and prior verification. Studio explains blocked actions, checks duplicate links and self-parenting, and flags misplaced date or place fields. Hypotheses and manual follow-up stay subject to review.
* English and Dutch labels, warnings and regression coverage now include privacy settings, search and parent review. Core API v1 remains available. No dependency changes.

## Downloads

Verify the Windows-x64 ZIP against SHA256SUMS.txt or its .sha256 file before extraction. Install the Microsoft Visual C++ x64 runtime separately. The executables are unsigned. Extract into a fresh folder and run GeneaCheck.exe. Back up projects before upgrading. The Source ZIP is also embedded in the Windows package. Compliance contains license, provenance and relinking materials. Use the supplied Source ZIP for rebuilding.
