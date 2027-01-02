# 1.0.8 · GEDCOM encoding and verified full export

- #18 adds GEDCOM ANSEL and CP1252. Review an encoding sample before correcting CHAR. Original source bytes remain available. No blanket compatibility claim is made for The Master Genealogist. IBMPC is not a Windows-1252 alias.
- #19 makes preview optional for full GEDCOM export. Confirm each export and choose a new local file. Studio checks the written data and revision before publishing the file. Cancel during preparation or verification.
- Full GEDCOM files include living people, notes and media paths regardless of research privacy settings. Keep the project and document folder. Filtered copies are tracked separately in #20.

# 1.0.7 · Duplicate review and large projects

- #15 · Studio and MCP score namesakes using dates and family evidence. MCP uses visible records. Existing review decisions are retained.
- #16 · Large lists use virtual tables, searches run in batches and selected calculations support cancellation. Note changes reuse checked data. Each revision still stores the full GEDCOM text.
- Some operations can still pause the interface on large trees. Wait for cancellation to finish before continuing.

# 1.0.6 · Security, Privacy & Reliability Update

Thank you to @tomvercauteren77-cmd for reporting all eight findings in [issue #14](https://github.com/danielveresbelgium/GeneaCheck-Studio/issues/14).

* Require local paths for automatic file access and one-time approval for supported network documents.
* #14 · Await the Studio pipe asynchronously. Revoke a cancelled branch request during review, confirmation and final transaction verification.
* #14 · Share whole-token masking across research and publications. Remove the 3,000-term cutoff. Retain historical date ranges and valid ISO dates in the contact filter.
* #14 · Use one Markdown table writer for reports and project findings, including multiline and pipe-containing cells.
* #14 · Reuse the in-memory reservation index for appended revisions. Recheck history on invalidation. Add Windows pull request regression coverage.

* #14 · Recheck permissions after computing the final plan digest. Cover overlapping private names, protected IDs, additional telephone formats and literal Markdown image syntax.

# 1.0.5 · Family Branch Management & AI Integration Update

* #1 — Children in the family tree and chart exports follow birth order. Partial dates use the earliest date. Ties keep CHIL order. Unknown, invalid and conflicting dates come last. Baptisms are excluded. The GEDCOM order stays intact.
* #3 — Review a family branch before deletion. Including the selected person or partners is optional. Shared relatives are protected. Studio verifies a backup, commits one revision and supports Undo and Redo.
* #3 — Choose Read-only, Research Mode or Edit Mode per project. Edit adds only a locally confirmed branch request. Connect Unsloth Desktop with the generated command. GeneaCheck Research Skill 0.1.2 supports the workflow.

[Release assets and installation notes](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/tag/v1.0.5) · [Local release notes](RELEASE_NOTES.md). Research Skill 0.1.2 is distributed separately.

# 1.0.4 · Data Integrity & Safety Update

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

# 1.0.3 · 2026-12-28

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

# 1.0.2 · 2026-12-26

The family tree **Actions** button opens its menu at the cursor again. Before deleting a person, Studio identifies blocking family roles, research links and incoming GEDCOM references, including one-sided and nested links. Review the reported IDs before detaching anything. Confirmed deletions preserve Undo/Redo and the integrity of remaining records.

## Research across a project

* `project_possible_duplicates` compares names, life spans and visible relatives. Check ancestry paths and cycle warnings before considering a merge. The scan retains up to 32 recent people per name key and can miss pairs.
* `project_date_conflicts` distinguishes impossible sequences from uncertain dates. A baptism more than one calendar year after the latest possible birth triggers a warning by default. Set `baptism_years` from 0 to 100 for the current call.
* `project_relationship_audit` checks reciprocal links, family roles, cycles and parental ages.
* `project_missing_data` separates missing given names from missing surnames. It distinguishes a record without a citation from an event without one. A citation alone does not establish accuracy.
* With `--reports`, `source_get` retains ID and title and adds paginated citations, metadata and availability indicators. Extended text requires living-person access. Transcriptions may be clipped. The original document remains unopened.

Check coverage, privacy exclusions and revision before interpreting counts. Hidden relatives can conceal a cycle. Follow next_offset until null and restart if the revision changes.

# 1.0.1 · 2026-12-24

* Delete Family is available in Families and the tree context menu. Review the members and details before confirming. Family events and attached citations are removed, project evidence is detached, and individual records and independent sources remain.
* Person merges retain the chosen record's administrative timestamp when both exist. Preview shows omitted values. Alternative names, linked evidence and compatible annotations remain. Conflicting privacy restrictions still require review.
* Tree cards use recorded SEX values. Blue indicates M, pink F and grey any other or absent value. Masked people remain neutral in exported charts.
* The English and Dutch Advanced GEDCOM Editor shows named links, field descriptions and raw lines. It validates changes and updates reciprocal family links. Use Undo and Redo in Studio after saving.

Core API v1, the project format and dependency pins are unchanged.

# 1.0.0 · 2026-12-23

Updated Studio, CLI and MCP version resources from RC3. Included the matching source package, codec and Rust notices, AOM patent terms and corrected static relinking helper. No feature, dependency or project format changes from RC3.

# 0.9.3 RC1 · 2026-12-23

Filtered source access, SQLite sidecar checks, CLI capability limits, Settings configuration helper, Dutch detail labels, tree wait cursor and refreshed PDFium. Core v1 and existing project format preserved.

# 0.9.2 · Phase 3 development

Local stdio MCP server, Core v1 scoped views, separate outcome and evidence grade, submission provenance, structured validation issues, historical name matching, expanded research context, bilingual report display and text export. Reuse unchanged genealogy checks within CLI and MCP submission transactions. No schema migration.

# Change log

## 0.9.1 · Phase 2 development

- Added the local bilingual Windows CLI, Core v1 filters and pending discovery submission with dry run and repeat detection.
- Coordinated project writes with OS locks and stale snapshot checks. Added packaged integration tests, synthetic fixtures and benchmarks.
- Retained the existing project schema, GUI review and backup policies. No public release.


## 0.9.0 · Core API

Added Core v1, scoped discovery submission, revision-bound approvals and transactional provenance. Shared report labels no longer load widgets. Existing SQLite schema and original GEDCOM bytes remain unchanged.

## 0.8.0

- Create an empty GEDCOM 7 project with project-only metadata and start with a root person.
- Discover external language packs. Validate placeholders and localize findings, research review, reports and backup controls.
- Replace per-edit database copies with scheduled, manual and protective recovery sets. Verify managed files and restore into a new project. Preserve legacy backups and revision-based Undo/Redo.

## 0.7.2

- People, families and selectors use surname-first names. Search either order. The tree menu adds sibling navigation and research for the selected person.
- The workspace and dialog now share a sortable review table, evidence details and separate research outcomes and review decisions.
- Delete individual results, entire saved requests, rejected results or all results. Undo restores results. Imported records and provenance stay intact.
- Family context resolves both directions of GEDCOM links and marks withheld relatives. Source selection no longer fills record titles, URLs or access dates. Review remains mandatory.

## 0.7.1

- Updated the icon and anchored Settings beneath navigation.

## 0.7.0

- Added optional AI provider and research source settings, bounded context, transmission previews and cancellable chat.
- Added consented Open Archives name search, manual searches, transcription and image analysis, evidence review and reversible additive imports.
- Added synthetic regression coverage, packaged provider and navigation checks, feasibility notes and illustrated review examples. No database migration.

## 0.6.0

- Expanded Add Person and Create Family. Added searchable linking, two-parent creation, explicit union events, siblings and half-siblings.
- Added tree shortcuts, contextual editing and reviewed removal or deletion. Retained transactional history and original GEDCOM encoding.
- Added privacy-filtered CSV and Markdown workbook output, synthetic tests and packaged family workflow checks.

## 0.5.1

- Added project location, draft indicators, Save Project and Save Project As with keyboard shortcuts. Independent copies include managed media across all revisions.
- Fixed the PySide6 export chooser, protected existing destinations and improved export error messages.
- Added real Qt dialog and restart tests. The packaged smoke test exercises ten formats.

## 0.5.0
- Sort people, families and selectors without changing record order.
- Add bilingual reports, reusable settings, privacy review, preview and local file verification.
- Add PDF and editable Word reports, Excel workbooks, single-file websites and vector, tiled and raster tree charts.
- Keep complete GEDCOM and JSON separate from filtered publications. Support CSV and Markdown findings.

## 0.4.0
- Midpoint family connectors, recorded-marriage styling, closed dropdown wheel protection and deliberate review of repeated family roles.
- Source and event citation management, local document storage, image and PDF viewing and transcription import.
- Research tasks, separate evidence assessments, source checks and project-only export warnings. Versioned research data uses the existing SQLite revision model.

## 0.3.0
- Added Family Tree, guided person and family creation, weighted duplicate evidence and editable multilingual variants.
- Added a four-step merge wizard, protected preview, complete pre-merge backup, transaction verification and a reversible audit trail.
- Added a separate similar-family warning, synthetic graph fixtures and a Windows benchmark.

## 0.2.0
- English first-run interface, Dutch option, two themes, welcome project, Help and eight navigation sections.
- Named people and families, guided issue review, validation preview, editable date and place fields, atomic relationship updates and cycle checks.
- Comparison with match, difference and missing-data highlights. Review notes, exception decisions and revalidated history.
- Export selection with current errors and warnings. Windows bundle includes a sample tree and a smoke check. No database migration.

## 0.1.0
Initial local Windows release with GEDCOM line storage, SQLite revisions, checks, two languages, technical record editing and verified export.


Additional 1.0.2 QA: configurable baptism delay, coverage reasons, visible ancestry across mixed families, lifespan comparison, name components and event citation scope.
