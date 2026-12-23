# GeneaCheck Studio 1.0.0

This release promotes the verified 0.9.3 RC3 build unchanged. The application, original packages and build records retain that version and their pre-release wording. This release notice and the compliance supplement supersede earlier distribution instructions.

* [Windows x64 with required notices](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/download/v1.0.0/GeneaCheck-Studio-1.0.0-Windows-x64.zip) — extract both the outer package and its original Windows ZIP. Keep the Compliance folder alongside GeneaCheck. Run GeneaCheck.exe. Windows 11 x64 requires the [Microsoft VC++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe). Executables are unsigned. Independent clean Windows verification is outstanding.
* [Complete corresponding source](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/download/v1.0.0/GeneaCheck-Studio-1.0.0-Corresponding-Source.zip) — includes the original application source ZIP, Sources, patches, licence texts, build instructions and additional source materials. Use this package for dependency sources. GitHub's automatic source snapshots contain only repository files.
* [Compliance supplement](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/download/v1.0.0/GeneaCheck-0.9.3-RC3-Compliance.zip) — also included in both downloads. Keep all notices with redistributed copies. The AV1 implementation includes the Alliance for Open Media Patent License 1.0 in Compliance/Codec-notices.txt and in the root of the supplied libaom source archive.
* [SHA-256 checksums](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/download/v1.0.0/SHA256SUMS.txt) — compare with Get-FileHash before opening.

Studio is GPL-3.0-only. The Windows lxml extension uses GNU libiconv 1.19, copyright 1999–2026 Free Software Foundation, Inc., under LGPL-2.1-or-later. Modification for personal use and reverse engineering to debug modifications are permitted. See Compliance/RELINK.md and GeneaCheck/notices/libiconv-LGPL-2.1.txt. Full relinking was not independently rehearsed.

The verified build passed 181 automated tests, 12 packaged CLI tests, 10 packaged MCP tests, three GUI checks and Codex app-server integration. Use trusted genealogy files and back up your projects.

## Original build record

# GeneaCheck Studio 0.9.3 RC3

Private RC3 requires the [Microsoft VC++ x64 runtime](https://aka.ms/vs/17/release/vc_redist.x64.exe) installed separately. See [build instructions](SOURCE-ACCESS.md) and [security limits](Security-assessment.md).

Private Windows 11 x64 evaluation with Core API v1. Extract the complete folder and start GeneaCheck.exe. See [installation and recovery](QUICKSTART.md).

Settings now generates opt-in Codex and Claude configuration without writing client files. Filtered source lookup requires a visible individual citation. Linked project sidecars are rejected by MCP. CLI sessions enforce restricted capabilities in Core. PDF previews use PDFium 161. Tree initialization shows a wait cursor. English and Dutch have matching catalogs. No schema migration.

Unsigned. Use test copies. Large projects can hold a write lock for seconds. Free text may identify living people. Claude Desktop and an independent clean Windows machine remain unverified. Only initialization-based MCP through 2025-11-25 is supported. Provider and model integrations remain experimental. Public distribution requires a separate source and redistribution review.
