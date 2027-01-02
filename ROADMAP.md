# Release roadmap

## 1.0.9 · Planning target

- #20 · Evaluate separate masked and exclusion-based GEDCOM copies with privacy and integrity checks.

## 1.0.8 · GEDCOM encoding and verified full export

- #18 adds GEDCOM ANSEL and CP1252. Review an encoding sample before correcting CHAR. Original source bytes remain available. No blanket compatibility claim is made for The Master Genealogist. IBMPC is not a Windows-1252 alias.
- #19 makes preview optional for full GEDCOM export. Confirm each export and choose a new local file. Studio checks the written data and revision before publishing the file. Cancel during preparation or verification.
- Full GEDCOM files include living people, notes and media paths regardless of research privacy settings. Keep the project and document folder. Filtered copies are tracked separately in #20.

## 1.0.7 · Duplicate review and large projects

- #15 · Studio and MCP score namesakes using dates and family evidence. MCP uses visible records. Existing review decisions are retained.
- #16 · Large lists use virtual tables, searches run in batches and selected calculations support cancellation. Note changes reuse checked data. Each revision still stores the full GEDCOM text.
- Some operations can still pause the interface on large trees. Wait for cancellation to finish before continuing.

## 1.0.6 · Security, Privacy & Reliability Update

* #14 — Review MCP cancellation, report privacy, Markdown tables, revision performance and Windows regression coverage.

## [1.0.5](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/tag/v1.0.5) · Released · Family Branch Management & AI Integration Update

* #1 — Children in the family tree and chart exports follow birth order. Partial dates use the earliest date. Ties keep CHIL order. Unknown, invalid and conflicting dates come last. Baptisms are excluded. The GEDCOM order stays intact.
* #3 — Review a family branch before deletion. Including the selected person or partners is optional. Shared relatives are protected. Studio verifies a backup, commits one revision and supports Undo and Redo.
* #3 — Choose Read-only, Research Mode or Edit Mode per project. Edit adds only a locally confirmed branch request. Connect Unsloth Desktop with the generated command. GeneaCheck Research Skill 0.1.2 supports the workflow.

## 1.0.4 · Data Integrity & Safety Update

- #4–#5 Preserve review annotations, reserve historical identifiers and revalidate proposals.
- #6–#7 Protect event and citation associations and persistent discovery identities.
- #8–#10 Preserve resolved notes and chronology checks and prevent dangling references.
- #11 Inspect integrity locally from the desktop and export a read-only report.

- #12 Per-user Inno Setup installer alongside portable ZIP.
- #13 Opt-in GitHub stable checks and verified downloads.

[Milestones](https://github.com/danielveresbelgium/GeneaCheck-Studio/milestones)

## Earlier releases and longer-term backlog

### 1.0.3 · Released

Privacy profiles, ranked search and parent review.

### 1.0.2 · Released

The tree Actions menu opens at the cursor again. In 1.0.1, right-click the person’s card to open the context menu.

### Earlier planning notes

#### After 0.8.0

Empty projects, external language packs and managed recovery sets are available. Next evaluate plural rules beyond two forms, accessibility with longer translations and large recovery sets on removable storage.

#### After 0.7.0

1. Test native desktop gateways separately with key rotation, TLS, token accounting and model-specific image budgets. Add validated structured generation and read-only tools only after capability checks.
2. Pursue FamilySearch compatibility review, Europeana project access and archive-specific permissions. Add per-item rights tracking, persistent request budgets, source deduplication and record-level retrieval for permitted collections.
3. Add source-linked event occurrences, better multilingual identity comparison, evidence-specific overrides and explicit reconciliation of existing people. Separate visual readings from verified transcripts. Complete Dutch terminology and accessibility testing.
4. Move projection and validation off the UI thread, test larger mixed-language datasets and package on a clean Windows profile.

Delivered in 0.6.0 — direct family editing, two-parent transactions, half-siblings, reviewed deletion and workbook text exports.

Next priorities include guided reassignment of research links during deletion, compact family cards for parentless groups, and profiling the first render at 50,000 people.

1. Test larger multi-generation files, independently verify GEDCOM conformance, expand calendar and ANSEL support, and add richer review tracking for repeated findings.
2. Add background checks, indexed views, incremental storage and backup performance. Improve assisted repair of annotated links and add bulk repository reconciliation and citation templates.
3. Add graph layout options for dense cousin networks, family-level comparison and provenance per selected fact. Measure matching quality on curated multilingual examples and introduce cancellable background indexing. Keep separate records until explicit confirmation.
4. Test print output in native Office and across scripts. Add cancellable background exports, a document redaction workflow and chart routing for dense branches. Verify accessibility, licensing, code signing and a clean Windows installation before broader distribution.


5. Prioritize permanent identifiers for individual event occurrences, assisted link review after restructuring, document package export, hash rescans and version-aware mappings for archive-specific metadata. Extend image support to multi-page TIFF browsing and very large scans.
