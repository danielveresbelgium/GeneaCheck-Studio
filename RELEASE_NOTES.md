# GeneaCheck Studio 1.0.1

Studio 1.0.1 requires the [Microsoft VC++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe) installed separately. See [build instructions](SOURCE-ACCESS.md) and [security limits](Security-assessment.md).

Windows 11 x64 desktop application with Core API v1. Extract the complete folder and start GeneaCheck.exe. See [installation and recovery](QUICKSTART.md).

* Delete Family is available in Families and the tree context menu. Review the members and details before confirming. Family events and attached citations are removed, project evidence is detached, and individual records and independent sources remain.
* Person merges retain the chosen record's administrative timestamp when both exist. Preview shows omitted values. Alternative names, linked evidence and compatible annotations remain. Conflicting privacy restrictions still require review.
* Tree cards use recorded SEX values. Blue indicates M, pink F and grey any other or absent value. Masked people remain neutral in exported charts.
* The English and Dutch Advanced GEDCOM Editor shows named links, field descriptions and raw lines. It validates changes and updates reciprocal family links. Use Undo and Redo in Studio after saving.

No project migration. Keep the Source ZIP available alongside the Windows ZIP. The included compliance archive records earlier builds. Use the root RELINK.md for this release.

Unsigned. Use test copies. Large projects can hold a write lock for seconds. Free text may identify living people. Claude Desktop and an independent clean Windows machine remain unverified. Only initialization-based MCP through 2025-11-25 is supported. Provider and model integrations remain experimental. Dependency versions are unchanged from 1.0.0. The Windows ZIP includes the matching Source ZIP, licences and corrected libiconv relinking instructions. Independent relinking compilation is outstanding. See SOURCE-ACCESS.md for external PDFium checkouts.

## Known issue in 1.0.1

In the interactive family tree, clicking **Actions** displays `name 'QCursor' is not defined`. This issue is scheduled for 1.0.2. In 1.0.1, right-click the person’s card to open the context menu.
