<p align="center"><img src="assets/geneacheck.png" width="104" alt="GeneaCheck Studio tree and checkmark"></p>

<p align="center">
  <a href="https://danielveresbelgium.github.io/Software-Documentation/en/"><img src="https://img.shields.io/badge/English-User%20Guide-165B83?style=for-the-badge" alt="English User Guide"></a>
  <a href="https://danielveresbelgium.github.io/Software-Documentation/nl/"><img src="https://img.shields.io/badge/Nederlandstalige-Handleiding-147561?style=for-the-badge" alt="Nederlandstalige Handleiding"></a>
</p>

Studio 1.0.8 requires the [Microsoft VC++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe) installed separately. See [build instructions](SOURCE-ACCESS.md) and [security limits](Security-assessment.md).

# GeneaCheck Studio

## 1.0.8 · GEDCOM encoding and verified full export

- #18 adds GEDCOM ANSEL and CP1252. Review an encoding sample before correcting CHAR. Original source bytes remain available. No blanket compatibility claim is made for The Master Genealogist. IBMPC is not a Windows-1252 alias.
- #19 makes preview optional for full GEDCOM export. Confirm each export and choose a new local file. Studio checks the written data and revision before publishing the file. Cancel during preparation or verification.
- Full GEDCOM files include living people, notes and media paths regardless of research privacy settings. Keep the project and document folder. Filtered copies are tracked separately in #20.

See the [release notes](RELEASE_NOTES.md) for the Windows files and verification instructions.

- #15 · Studio and MCP score namesakes using dates and family evidence. MCP uses visible records. Existing review decisions are retained.
- #16 · Large lists use virtual tables, searches run in batches and selected calculations support cancellation. Note changes reuse checked data. Each revision still stores the full GEDCOM text.
- Some operations can still pause the interface on large trees. Wait for cancellation to finish before continuing.
* Core API v1 and the Research Skill 0.1.2 tool catalog are unchanged.

[Download the latest stable version](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/latest) · [Versie installeren](HANDLEIDING.md#installeren-en-bijwerken). Per-user setup or portable ZIP. See [installation and opt-in updates](USER_GUIDE.md#installation-and-updates). [Roadmap](ROADMAP.md) · [Integrity checks](docs/identity.md)

**1.0.8 · Core API v1 · Windows 11 x64 · GPL-3.0-only**

[Quick start](QUICKSTART.md) · [Snel aan de slag](QUICKSTART-NL.md) · [English guide](USER_GUIDE.md) · [Nederlandse handleiding](HANDLEIDING.md) · [Release notes](RELEASE_NOTES.md)

GeneaCheck Studio helps genealogists check a family tree, compare evidence and review proposed changes. Start with a new project or import GEDCOM into a separate file. You can work offline without Codex, Claude, Python or an AI model.

![Checking a fictional family with conflicting dates](docs/screens/tree.png)

## Documentation

The [online user guide](https://danielveresbelgium.github.io/Software-Documentation/) offers comprehensive coverage in English and Dutch. Illustrated step-by-step instructions walk you through installation, your first family tree and troubleshooting. The guide also introduces local AI for beginners and explains how to connect an AI client through MCP and use the GeneaCheck Research Skill.

## What you can do

- Inspect dates, missing references, family relationships and possible duplicates. Compare people before merging.
- Edit people and families from the interactive tree. Preview changes, keep backups and undo or redo whole revisions.
- Organize records, citations, research tasks and transcriptions. Review images and PDFs alongside the tree.
- Prepare archive searches, compare documentary evidence and approve selected discoveries in one operation.
- Export GEDCOM, PDF, Word, Excel, CSV, Markdown, HTML, JSON and tree charts in SVG, PNG or PDF. Available formats depend on the report.

[Branch preview](docs/screens/branch-en.png) · [Voorvertoning familietak](docs/screens/branch-nl.png) · [Discovery review](docs/screens/review.png) · [Nederlandse beoordeling](docs/screens/review-nl.png) · [Instellingen](docs/screens/settings-nl.png)

The branch previews show Studio 1.0.5 with fictional data. The older tree, discovery and settings examples illustrate fictional records and may differ in layout. See the [earlier screenshot series](screenshots/README.md). To investigate a duplicate, compare dates, relatives and original sources. Keep uncertain identities separate. Record the archive, page or image number in Sources and attach a citation to the relevant fact.

## Install on Windows 11 x64

1. Install the [Microsoft VC++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe). Open the [latest stable release](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/latest) and expand **Assets**.
2. Choose the file ending in `-Windows-x64-Setup.exe` (per user) or `-Windows-x64.zip` (portable) and download `SHA256SUMS.txt` from the same release. Follow the [verification and SmartScreen instructions](USER_GUIDE.md#installation-and-updates) before opening either file. Check the signing status in the release notes.
3. Run the verified installer or extract the entire portable archive into a new folder and open `GeneaCheck.exe`. Keep `_internal` and the other folders together.

[Install, upgrade or remove Studio](USER_GUIDE.md#installation-and-updates) · [Installeren, bijwerken of verwijderen](HANDLEIDING.md#installeren-en-bijwerken)

Tested on Windows 11 x64 with standard Windows fonts. No separate Python installation, GPU, login or internet connection is required for core use. Allow space for project revisions, backups and any managed documents. Keep user data outside the application folder.

## First project

Getting started? Follow the illustrated tutorial [Your first family tree in 15 minutes](https://danielveresbelgium.github.io/Software-Documentation/en/geneacheck/begin.html).

1. Press **Ctrl+N** for **New Project**, choose a folder and select **Add First Person**. You can also try the example or import GEDCOM.
2. Run checks and open **Findings**. Compare the dates and sources behind a warning before deciding what to edit.
3. Open **Family Tree** to inspect the relationships. Use **Save Project** to verify the current revision. Reopen the project to continue work.
4. Choose **Export & Reports** and a new filename. Keep the original GEDCOM and independent backups.

## Backups and translation

Edits are saved as revisions. Settings → Backups defaults to one scheduled copy per open project per day and retains ten. Protect merges and discovery imports, create manual checkpoints and restore a verified version to a new file. Managed documents travel with the recovery set. Linked files remain external.

English is the default. Choose Nederlands or install another JSON pack through Settings → Translation folder and restart. See [Contributing translations](TRANSLATING.md).

## Optional CLI and AI clients

Open PowerShell in the installed or extracted program folder. Run `.\geneacheck-cli.exe --version` and then `.\geneacheck-cli.exe --project "C:\Trees\Example.gcs" project info` with your test path. The [CLI](docs/cli/README.md) runs with your Windows permissions. Raw commands can disclose the whole project.

For one local project use **Settings → Connect an AI client (MCP)**. Choose a test copy and a client. Save Read-only, leave both boxes clear and copy the generated entry. See [MCP access levels](docs/mcp/configuration.md). Back up your client settings. For Unsloth use the single stdio command. Otherwise merge only that entry into [Codex](docs/mcp/codex-integration.md) or [Claude Desktop](docs/mcp/claude-integration.md) and restart. Claude is documented and untested. Ask for project_info and verify the counts. The client starts the server. Review [privacy](docs/mcp/privacy.md) before granting more access. Wait for writes to finish and reopen Studio after submissions. GeneaCheck cannot control other terminal or file access you give the client.

## Optional research and AI

Settings is at the bottom of the sidebar. Under **AI Providers**, configure a separately running OpenAI-compatible server. Prefer a local numerical loopback address, such as `http://127.0.0.1:PORT/v1` with the server's actual port. Test the connection, discover models and set the limits. A server may support model listing without supporting chat or images. No model is included.

Under **Research Sources**, websites start in manual mode. Automated research depends on each archive's permitted access. Only the Open Archives adapter supports a confirmed official API name lookup in this version. No background crawling. Observe access, copying and redistribution rules for each item.

Use **AI Research** to choose a person, scope and question. Supply an authorized excerpt and locator. Review the transmission preview, then compare any resulting claim with the original evidence. **AI-generated discoveries require human review.** Accepting a proposal and approving the final import are separate decisions. A matching name or a model response cannot establish identity.

## Research review

Right-click a tree card to explore siblings or research that person. Check the family scope before sending a request. In Discoveries, search either name order and filter outcomes separately from review decisions. Expand technical details only when needed. A configured archive is a research destination. A source citation needs independently checked evidence.

Read the full summary and consulted sources below the overview. Export the report for a second opinion. GeneaCheck does not verify historical claims or guarantee AI accuracy.

Deleting research results preserves imported facts and citations. Undo restores the previous revision. Saved context, raw model output and historical revisions can contain personal information.

## Privacy and limitations

- Windows DPAPI protects saved provider keys. Enter credentials only in the key field. Projects, backups, documents and exports may contain sensitive information and are not encrypted by this feature.
- Check every excerpt, image and note for living people. Structured privacy filtering cannot redact free text. Confirm where a local proxy forwards information. External providers have their own retention policies.
- Discovery import is additive. Existing-record corrections, witness details and marriage events require manual editing. Incomplete evidence or a conflicting claim can block a proposal.
- Image support depends on the selected model. The built-in AI Research Assistant disables streaming and tool execution. External MCP hosts have separate permissions. The local llama.cpp backend was tested with Gemma 4 and Qwen4 during the 0.7.0 development cycle. Other gateways and hosted providers are unverified.
- Large projects may pause during validation or backups. Technical previews preserve original data and provider text. Check results before publication.

## Build from source

When the matching release is available, verify and extract the attached `GeneaCheck-Studio-<version>-Source.zip` separately. GitHub’s automatic source snapshots omit the bundled dependencies. Follow [source preparation](SOURCE-ACCESS.md) including the SQLite replacement and patched OpenSSL environment before running Build.bat.

Run `.\.venv\Scripts\python.exe make_icon.py` to regenerate the PNG and ICO from the SVG. Build.bat produces the runtime directory. Include the guides, licence and notices when redistributing it.


**GNU libiconv 1.19** © 1999–2026 Free Software Foundation, Inc. The Windows lxml extensions use this library under [LGPL 2.1 or later](notices/libiconv-LGPL-2.1.txt). You may modify the work for your own use and reverse engineer it to debug changes. Follow [RELINK.md](RELINK.md) for replacement.

Keep the packaged codec and AOM patent terms (`Compliance/Codec-notices.txt`), `Compliance/Nested-notices.txt`, `Compliance/Rust-notices.txt`, all existing notices and [source access](SOURCE-ACCESS.md) with every copy. AOM Patent License 1.0 §1.2.1 requires licensees relying on the grant to make their Necessary Claims available under that licence and reproduce its text with the implementation. The AOM source archive retains PATENTS at its root.

## Earlier releases

See the [changelog](CHANGELOG.md) for the full history. The following measurements and examples refer to earlier versions.

### Changes in 1.0.3

Review the new **Privacy & Research** settings before connecting MCP. Choose strict, historical or unrestricted access and check excluded people locally. Name search now ranks variants and parent review can link an existing person. See [release notes](RELEASE_NOTES.md) and [MCP privacy](docs/mcp/privacy.md).

### Changes in 1.0.2

The family tree **Actions** button opens its menu at the cursor again. Before deleting a person, Studio identifies blocking family roles, research links and incoming GEDCOM references, including one-sided and nested links. Review the reported IDs before detaching anything. Confirmed deletions preserve Undo/Redo and the integrity of remaining records.

#### Research across a project

* `project_possible_duplicates` compares names, life spans and visible relatives. Check ancestry paths and cycle warnings before considering a merge. The scan retains up to 32 recent people per name key and can miss pairs.
* `project_date_conflicts` distinguishes impossible sequences from uncertain dates. A baptism more than one calendar year after the latest possible birth triggers a warning by default. Set `baptism_years` from 0 to 100 for the current call.
* `project_relationship_audit` checks reciprocal links, family roles, cycles and parental ages.
* `project_missing_data` separates missing given names from missing surnames. It distinguishes a record without a citation from an event without one. A citation alone does not establish accuracy.
* With `--reports`, `source_get` retains ID and title and adds paginated citations, metadata and availability indicators. Extended text requires living-person access. Transcriptions may be clipped. The original document remains unopened.

Check coverage, privacy exclusions and revision before interpreting counts. Hidden relatives can conceal a cycle. Follow next_offset until null and restart if the revision changes.

#### Muse Glimmer 1.5 30B field test

| Measurement | 1.0.1 | First 1.0.2 build | 1.0.2 QA |
|---|---:|---:|---:|
| Context used | 44.6k | 29.7k | 37.8k |
| Generation (tokens/s) | 61.1 | 55.4 | 56.6 |

In this task the QA build used 15.2% less context than 1.0.1 and produced a more complete and reliable research report according to the tester. The project revisions differed by one deleted person. These observations apply to this run only. Other workloads and hardware can yield different results.

### Changes in 1.0.1

* Delete Family is available in Families and the tree context menu. Review the members and details before confirming. Family events and attached citations are removed, project evidence is detached, and individual records and independent sources remain.
* Person merges retain the chosen record's administrative timestamp when both exist. Preview shows omitted values. Alternative names, linked evidence and compatible annotations remain. Conflicting privacy restrictions still require review.
* Tree cards use recorded SEX values. Blue indicates M, pink F and grey any other or absent value. Masked people remain neutral in exported charts.
* The English and Dutch Advanced GEDCOM Editor shows named links, field descriptions and raw lines. It validates changes and updates reciprocal family links. Use Undo and Redo in Studio after saving.


## Licence

Copyright © 2026 GeneaCheck Studio contributors. The application code, original artwork and project documentation are licensed under [GNU GPL version 3 only](LICENSE) (GPL-3.0-only), without warranty. Dependencies retain their respective licences. See [Third-party notices](THIRD_PARTY_NOTICES.md) and [licence texts](notices/).

## GEDCOM files

Studio reads GEDCOM ANSEL and treats ANSI, CP1252 and WINDOWS-1252 as Windows-1252. Review mislabeled files in Studio before using them with other clients. Full GED export includes living people and media paths whatever your research privacy profile. Review the [encoding and verification rules](ARCHITECTURE.md#gedcom-interchange) before sharing.
