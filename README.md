<p align="center"><img src="assets/geneacheck.png" width="104" alt="GeneaCheck Studio tree and checkmark"></p>

# GeneaCheck Studio

**A Windows genealogy workbench for checking family trees, comparing evidence and reviewing changes.** Start a new project or import a GEDCOM into a separate project, investigate possible mistakes, and export a reviewed copy. The core workflow works offline in English and Dutch.

[Download for Windows x64](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/latest) · [English guide](USER_GUIDE.md) · [Nederlandse handleiding](HANDLEIDING.md) · [Release notes](RELEASE_NOTES.md)

![Family tree with a newly reviewed parent and Settings anchored at the bottom of the sidebar](screenshots/07-family.png)

## What you can do

- Inspect dates, missing references, family relationships and possible duplicates. Compare people before merging.
- Edit people and families from the interactive tree. Preview changes, keep backups and undo or redo whole revisions.
- Organize records, citations, research tasks and transcriptions. Review images and PDFs alongside the tree.
- Prepare archive searches, compare documentary evidence and approve selected discoveries in one operation.
- Export GEDCOM, PDF, Word, Excel, CSV, Markdown, HTML, JSON and tree charts in SVG, PNG or PDF. Available formats depend on the report.

| Research assistant | Evidence comparison |
|---|---|
| ![Research objectives and privacy controls](screenshots/03-assistant.png) | ![Comparing a proposal with a register entry](screenshots/05-evidence.png) |

[Providers](screenshots/01-providers.png) · [Research sources](screenshots/02-sources.png) · [Discoveries](screenshots/04-discoveries.png) · [Import preview](screenshots/06-preview.png)

The examples and screenshots use fictional families. Deliberate errors illustrate the checks.

## Install on Windows

1. Download **GeneaCheck-Studio-0.8.0-Windows-x64.zip** and the matching SHA-256 file from the [release](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/tag/v0.8.0).
2. In PowerShell, run `Get-FileHash .\GeneaCheck-Studio-0.8.0-Windows-x64.zip -Algorithm SHA256` and compare the result with the published digest.
3. Extract the entire archive to a writable folder. Open **GeneaCheck.exe** inside the GeneaCheck folder. Keep the adjacent **_internal** folder intact. For a desktop shortcut, create it from that executable to inherit the icon.

Tested on Windows 11 x64 with standard Windows fonts. No separate Python installation, GPU, login or internet connection is required for core use. Allow space for project revisions, backups and any managed documents. The executable is unsigned.

## First project

1. Press **Ctrl+N** for **New Project**, choose a folder and select **Add First Person**. You can also try the example or import GEDCOM.
2. Run checks and open **Findings**. Compare the dates and sources behind a warning before deciding what to edit.
3. Open **Family Tree** to inspect the relationships. Use **Save Project** to verify the current revision. Reopen the project to continue work.
4. Choose **Export & Reports** and a new filename. Keep the original GEDCOM and independent backups.

## Backups and translation

Edits are saved as revisions. Settings → Backups defaults to one scheduled copy per open project per day and retains ten. Protect merges and discovery imports, create manual checkpoints and restore a verified version to a new file. Managed documents travel with the recovery set. Linked files remain external.

English is the default. Choose Nederlands or install another JSON pack through Settings → Translation folder and restart. See [Contributing translations](TRANSLATING.md).

## Optional research and AI

Settings is at the bottom of the sidebar. Under **AI Providers**, configure a separately running OpenAI-compatible server. Prefer a local numerical loopback address, such as `http://127.0.0.1:PORT/v1` with the server's actual port. Test the connection, discover models and set the limits. A server may support model listing without supporting chat or images. No model is included.

Under **Research Sources**, websites start in manual mode. Automated research depends on each archive's permitted access. Only the Open Archives adapter supports a confirmed official API name lookup in this version. No background crawling. Observe access, copying and redistribution rules for each item.

Use **AI Research** to choose a person, scope and question. Supply an authorized excerpt and locator. Review the transmission preview, then compare any resulting claim with the original evidence. **AI-generated discoveries require human review.** Accepting a proposal and approving the final import are separate decisions. A matching name or a model response cannot establish identity.

## Research review

Right-click a tree card to explore siblings or research that person. Check the family scope before sending a request. In Discoveries, search either name order and filter outcomes separately from review decisions. Expand technical details only when needed. A configured archive is a research destination. A source citation needs independently checked evidence.

![Discoveries with synthetic family and evidence](screenshots/04-discoveries.png)

Deleting research results preserves imported facts and citations. Undo restores the previous revision. Saved context, raw model output and historical revisions can contain personal information.

## Privacy and limitations

- Windows DPAPI protects saved provider keys. Enter credentials only in the key field. Projects, backups, documents and exports may contain sensitive information and are not encrypted by this feature.
- Check every excerpt, image and note for living people. Structured privacy filtering cannot redact free text. Confirm where a local proxy forwards information. External providers have their own retention policies.
- Discovery import is additive. Existing-record corrections, witness details and marriage events require manual editing. Incomplete evidence or a conflicting claim can block a proposal.
- Image support depends on the selected model. Streaming and tool execution are disabled. The local llama.cpp backend was tested with Gemma 4 and Qwen4 during the 0.7.0 development cycle. Other gateways and hosted providers are unverified.
- Large projects may pause during validation or backups. Technical previews preserve original data and provider text. Check results before publication.

## Build from source

On Windows x64, install Python 3.13 or uv. From the extracted source tree run:

```powershell
.\Install.bat
.\.venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\Build.bat
.\dist\0.8.0\GeneaCheck\GeneaCheck.exe --smoke-test
```

Run `.\.venv\Scripts\python.exe make_icon.py` to regenerate the PNG and ICO from the SVG. Build.bat produces the runtime directory. Include the guides, licence and notices when redistributing it.

## Licence

Copyright © 2026 GeneaCheck Studio contributors. The application code, original artwork and project documentation are licensed under [GNU GPL version 3 only](LICENSE) (GPL-3.0-only), without warranty. Dependencies retain their respective licences. See [Third-party notices](THIRD_PARTY.md) and [licence texts](notices/).
