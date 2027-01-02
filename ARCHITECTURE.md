# GeneaCheck Studio 1.0.8 architecture

Studio, CLI and the local [MCP adapter](docs/mcp/architecture.md) share Core API v1 and one project. Settings renders configuration in memory. Filtered MCP source lookups require a visible personal citation. CLI sessions reject approval and application capabilities at construction.

## Studio 1.0.7

Background jobs use a modal Qt event loop and cooperative cancellation. SQLite stays on the owning thread. Revision reuse requires matching content and settings.

Run python benchmark.py 50000 and python benchmark.py 100000 in separate Windows processes with PYTHONHASHSEED=0 and QT_QPA_PLATFORM=offscreen. Times are seconds. Load includes synchronous import and selection. Detection repeats matching separately. First and redraw include graph capture. People measures navigation, search includes debounce and checks the final ID. SearchGap measures event-loop gaps only during search. Note measures a project write without repaint. Peak memory is the process peak working set in MiB. Repeat on the same machine before comparing.

## Studio 1.0.6

Tree display and chart ordering use birth dates without rewriting GEDCOM child links. The GUI and MCP share the family branch plan. Studio owns confirmation, verified backup and the revision transaction. See [MCP authorization](docs/mcp/security.md) and [Core services](docs/core-api/services.md).

## 0.9.1 · Command adapter

cli.py parses a bounded verb table with argparse and serializes a versioned result. Only app.api opens sessions or interprets genealogical operations. Core uses Project, research and Families. app.locking coordinates CLI sessions with Project.change. See [locking](docs/cli/project-locking.md) and [privacy](docs/cli/permissions.md). GeneaCheck.spec collects separate console and windowed entry points with shared runtime files. The console analysis excludes PySide6. A future host should bind Core directly and own its authorization, lifetime and disclosure policy.


## 0.9.0 · Core API

Studio and Core share the reviewed import, domain modules, SQLite revisions and managed files. See [the boundary and safeguards](docs/core-api/permissions.md).

## Project lifecycle and recovery

Project.new reserves the .gcs file exclusively. A UTF-8 GEDCOM 7 header and trailer initialize meta.original. Revision marks carry _project metadata. Imported files use the original byte-preserving path. Editors are modal. New Project verifies the current revision before switching databases.

Project.change still verifies the revision under BEGIN IMMEDIATE and rolls back on failed verification. Undo/Redo move meta.head. Merge, discovery import and research deletion signal one critical operation. Record removals and changes affecting at least 20 identified records trigger protection too. Migration and restoration ignore the optional switch. There is no schema migration in 0.8.0.

The active window checks the schedule shortly after opening and every minute. A per-project Qt lock and a second due check guard concurrent schedules. Worker tasks open separate SQLite connections. The UI remains paintable while input is held for consistency. Project.save_as uses SQLite backup, integrity_check and SHA-256 checks on managed media across revisions. Staged sets appear by rename. Only scheduled sets age out after a verified successor. Restore validates the digest and SQLite integrity, protects the current project and copies into a fresh path. External references remain links.

## Language packs

app/i18n.py discovers JSON beside the executable and validates against a packaged English reference. Qt settings retain the language code and backup preferences. app/legacy.json freezes identifiers embedded in validation hashes and settings. The widgets and publication projections share the same catalog lookup. See TRANSLATING.md.

## Family context and review

The previous default depth of zero never queued relatives. The final relationship projection then discarded every endpoint absent from the allowed set. Network edges came from family-side roles only. The resulting empty list could describe a scoped projection even when FAMC and FAMS existed. The individual record shown during comparison was a local rendering, not the outbound prompt.

app/relations.py indexes both sides without editing records. Shared parents are checked across families. Ambiguous parentage keeps a generic sibling label. app/research.py traverses this index within the depth, living-person and size limits. Family groups carry marriage details and citations when eligible. The preview includes the system instruction and structured user text. Image bytes and credentials are excluded from stored diagnostic context.

app/assistant.py records operation IDs, dates, objectives, submitted text context and model replies on approved saves. A website selection is separate from evidence metadata. Only a successful approved adapter response supplies an API access date. A response with filtered entries is distinct from an empty search. An index lead cannot authorize an import.

app/discoveries.py builds both review views. Qt user roles map sorted rows to revision indices. Outcomes are read-time projections for legacy claims. No invented request grouping, search history or dates. Deletion uses Project.change, retains imported entries under _importedResearch and never rewrites GEDCOM. Review and import validate claims separately. app/review_checks.py exercises the compiled UI with temporary data via --review-check followed by a new output directory.


## Historical 0.7.0 research flow

1. app/assistant.py collects objectives, person, depth and disclosure choices. app/research.py projects a limited Tree through Network. A capped breadth-first traversal includes allowed relatives, selected facts, citation titles, finding labels and optional notes. No provider sees database handles.
2. app/ai.py separates settings from project history. QSettings holds configuration and user-bound DPAPI ciphertext. The manual adapter has no retrieval. OpenArchives permits just one fixed HTTPS GET, five records and a per-process cooldown. The configured chat client uses a separate route and optional bearer. Qt handles network events while the modal progress window enforces cancellation and a deadline.
3. Human-supplied metadata and exact excerpts bind claims. Only inert JSON is parsed. The original, edited proposal, access date, identity explanation, conflicts and review state travel under _discoveries in revision marks. Model output cannot add a source URL or execute tools. Review saves create revisions without GEDCOM changes.
4. Approval rebuilds a detached proposal using expansion.propose, Tree.family, network.insert and expansion.differences. Exact normalized name matches and existing events trigger warnings. The diff shows GEDCOM additions including sources, citations and verification notes. The approved batch is recomputed, compared, backed up and written once through Project.change with a verification callback. Undo restores review states together with the text. A refresh reconstructs the current view.

Network waiting yields to Qt. Projection, decoding, validation and SQLite revisions are synchronous. API key protection does not encrypt projects, backups or exported information.

## 0.7.0 family transactions

The Qt Creation dialog composes one or two Member panels. All selectors use ordered presentation data. The graph holds transient suggestion controls outside the export scene. On commit it reselects by identifier and restores the transform, scene centre, depth and mode when possible.

app/expansion.py projects the current revision into a detached Tree. network.insert allocates identifiers against record IDs and pointer values. Tree.family checks roles, repeats and ancestry and updates reciprocal references. A half-sibling creates a separate family containing the shared parent and both children. No marriage follows from parentage. The proposal is serialized and checked against a multiset of previous findings by owner, message and detail. New structural defects block the change. A review reason becomes part of the revision label. Project.change retains the existing backup, encoding, SQLite and history protections. No schema migration is required.

Deletion first plans family detachment and refuses protected references. It does not garbage-collect source or media records. Workbook text formats flatten the filtered Publication tables. app/expansion_checks.py runs synthetic modal workflows in both unittest and packaged smoke mode.

## Storage boundary
The 0.1 SQLite schema remains unchanged. Existing revision JSON holds the new matching preferences and merge evidence. app/project.py opens an existing project or reads a new source into meta.original. Each revision holds complete text, review metadata and limits. Project.change validates encoding and version, runs the checks, applies the critical-operation policy, checks for a stale revision inside BEGIN IMMEDIATE and writes a single revision. Undo and Redo move the head. Exports create files exclusively and reread the bytes.

## Editing boundary
app/core.py parses the original line bodies and endings. app/tree.py builds an ordered view of each record. Unchanged nodes serialize from their original text. app/forms.py restores the initial draft before applying field bindings for each preview or save. The family form applies relationship changes to an isolated projection. The family ID scopes reciprocal changes. Removing annotated links is blocked when extra information would be discarded. Newly introduced parent-child edges are checked for a return path before serialization. The advanced editor remains in app/widgets.py.

## Checks and review
app/check.py retains the original rule set and severity order. app/presentation.py resolves names and source titles, prepares bilingual explanations, calculates approximate age ranges and builds comparison facts. The revision marks dictionary retains numeric legacy values and adds note and pair prefixes and a resolved archive. Revalidation compares the owning record, rule and selected relationship detail. Review state follows unambiguous active matches. A resolved entry references the earlier revision for display. Chronology checks also require interpretable evidence. Several same-rule issues in one record may share a tracking identity. History remains the source of earlier states.

## Windows interface
main.py starts Qt or runs the packaged smoke check. app/ui.py creates the navigation, welcome screen, filters and export dialog. Language and theme preferences use QSettings. The new language key defaults to English independently of old Dutch preferences. The bundled example contains no real personal data. Comparison uses the same record view as the editors. The merge planner and its safeguards are described below. No remote service is used.


## Family graph and creation
app/network.py indexes partners, children, parents and warning ownership. Breadth-first traversal stores a single card per record index, retains all visible connecting edges and limits the scene to 180 people. app/graph.py renders a Qt graphics scene. Generation rows follow first discovery. Family roles and the child-side pedigree are independent of sex. Creation reserves unused references, adds new records before the trailer, and delegates reciprocal editing to Tree.family on a detached tree. Only the finished text enters Project.change.

## Candidate generation
app/matching.py builds normalized name, alias, variant, date, place, kinship and source profiles. Name, shared-relative and date blocks retain the latest 32 entries each. A person may appear in several blocks. A per-person set avoids rescoring the same pair. Exact, normalized, alias, canonical or approximate name evidence contributes once. Date overlap adds evidence, disjoint ranges subtract it, and unknown values contribute nothing. A zero-to-100 clamp follows weighted addition. The result is a ranking aid. No training data or probability model is used. The existing validation path also checks for distinct families with the same partner pair.

## Merge boundary
app/wizard.py manages four explicit stages. app/merge.py builds a detached Plan for two uniquely identified people. It reconciles supported primary fields, retains alternatives, updates exact pointer values, checks family reciprocity and ancestry, and compares critical findings against the current tree. Embedded ambiguous pointers and incompatible metadata block commit. The planner rebuilds the preview and checks equality before passing a proposal to Project.change. Project.change backs up the database, checks for a stale head and reads the new revision inside the SQLite transaction for verification. A raised exception cancels the transaction. Existing snapshots implement persistent undo and redo.

The marks dictionary stores a merge entry keyed by revision with original records, retained and removed references, selections, before and after family text, rewritten links, confirmation time and validation findings. Review transfer compares stable owner IDs where possible. Retained revision history and backup files contain personally identifying data.


## 0.4.0 family safeguards
app/kinship.py groups graph edges by family, positions partners on generation rows, and calculates the relationship midpoint and child branch paths. A recorded MARR other than an explicit N selects a solid line. Shared parenthood alone gives a dotted connector. The QComboBox subclass in app/widgets.py ignores wheel input while its popup is closed. Repeated roles are reported by app/check.py. Tree.family rejects a rewrite of ambiguous repeated roles. Explicit repair combines compatible annotation subtrees and blocks irreconcilable details.

## Revision and document storage
No destructive SQL migration is required. app/archive.py materializes schema 1 of the _research object inside revision marks. It supplies empty documents, tasks and evidence collections in memory for earlier projects. Opening an older project performs no migration write. The first research change writes the new data in a revision. Earlier revisions remain readable. The application rejects newer research schema versions. Document paths are either absolute links or relative to the project parent. Exclusive copies use generated filenames and SHA-256 verification. Undo restores metadata. It deliberately retains copied bytes for history and redo. SQLite backups do not include external files.

Source records use SOUR, TITL, AUTH, REPO, PUBL, REFN, TEXT and NOTE. Named repositories use separate REPO records. Additional source fields use _TYPE, _PUBDATE, _COLLECTION, _REGISTER, _PAGE, _URL and _ACCESS. Citation structures use SOUR, PAGE, NOTE, DATA/TEXT, QUAY and the custom _ENTRY. Source checks are an on-demand list in Sources. app/library.py handles forms and navigation. app/viewer.py uses local Qt image codecs and PDFium with one rendered page at a time. It does not execute transcription services.

Research links use record identifiers, occurrence paths, document keys or finding fingerprints. A merge redirects record and document associations to the retained person. Person-specific subrecord associations are retained for review at person level with the former path in project metadata. Edits to occurrence order may require manual verification.


## Publication pipeline
ordering.py normalizes display keys using Unicode case folding, compatibility decomposition and accent removal. A family key uses named partners in record order. UI actions resolve the record behind each displayed row.

export_ui.py constrains formats and scopes, stores local presets and invalidates previews on input changes. report.py builds a detached Publication from the current project, applies scope, handles uncertain deaths and filters restricted text and media before serialization. No schema migration is required. tables.py supplies structured sections and cell values. printing.py renders PDF with ReportLab and DOCX with python-docx. Workbook cells use explicit strings. chart.py uses family graph geometry for vector drawing and rasterizes SVG via Qt. site.py embeds escaped data with offline navigation using text nodes. publish.py dispatches formats and exclusively creates and rereads report files. Whole-tree GEDCOM and JSON retain Project.export and bypass report filtering.

Rendering runs locally in memory. Preview and file creation can temporarily hold multiple copies. A report is a projection. Only the project with its associated files preserves full revision and research context.

## GEDCOM interchange

The whole-file codec in app/ansel.py implements prefix marks in reverse order using [GEDCOM 5.5.1 Appendix C](https://gedcom.io/specifications/ged551.pdf) and [documented extensions](https://chronoplexsoftware.com/gedcomvalidator/gedcom/GEDCOM%20ANSEL.pdf). Studio does not redistribute the evaluated ansel 1.0.0 wheel. Its MIT-licensed GEDCOM codec maps CD/CE to ordinary letters and can insert spaces after orphan marks. Studio retains the original byte forms on unambiguous intact lines and blocks ambiguous changes. Decomposed and precomposed edits must compare canonically. Finding keys hash the exact revision and are verified before comparing equivalent reimported findings.

The original byte stream stays in meta. An explicit import choice adds _import_encoding to revision 1 marks and corrects CHAR in project text. No schema migration. Use the same or a newer Studio for projects with overrides. Without a declaration or BOM the default is strict UTF-8. ANSI means Windows-1252 here. A BOM fixes the codec. A conflicting declaration requires confirmation, duplicate declarations require source review. No detector can reliably distinguish every mislabeled but decodable file.

Full GED export verifies a temporary file against the snapshot and current findings. SQLite checks and final publication run on the owner thread. Existing findings are preserved, including broken links. Verification does not certify GEDCOM conformance. The export does not copy files referenced by tags. Filtered GEDCOM is not available.

Run python benchmark_ged.py 100000 ANSEL and repeat with ANSI and UTF-8 in separate processes to measure validation on import, reopening and verified export. Peak memory is the Windows process peak working set in MiB.
