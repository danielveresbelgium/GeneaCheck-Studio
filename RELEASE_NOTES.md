# GeneaCheck Studio 0.7.2

- People, families and selectors use surname-first names. Search either order. The tree menu adds sibling navigation and research for the selected person.
- The workspace and dialog now share a sortable review table, evidence details and separate research outcomes and review decisions.
- Delete individual results, entire saved requests, rejected results or all results. Undo restores results. Imported records and provenance stay intact.
- Family context resolves both directions of GEDCOM links and marks withheld relatives. Source selection no longer fills record titles, URLs or access dates. Review remains mandatory.

## Install

Download **GeneaCheck-Studio-0.7.2-Windows-x64.zip**. Compare its PowerShell Get-FileHash SHA-256 result with the published checksum. Extract the whole ZIP, then start **GeneaCheck/GeneaCheck.exe**. Keep the _internal directory beside the executable. No Python installation is required. Existing versions can remain installed separately. Make an independent backup before working with valuable projects.

The source ZIP and GitHub source archives are for developers. The five .tar.xz files contain corresponding Qt library sources. Windows users only need the Windows ZIP.

## Verification

135 automated tests passed using fictional projects. Coverage includes GEDCOM import and export, project history, family editing, document output, provider configuration, mock research, controlled import and sidebar layout. A local llama.cpp chat with Qwen3.8-27B returned a traceable synthetic proposal. No live archive search was used to verify this release. See the English and Dutch guides for workflows.

## Limitations

The executable is unsigned. Tested on Windows 11 x64. No clean-machine certification. AI is optional and requires a separately configured provider. Tool calling and streaming remain disabled. Only Open Archives offers an opt-in name query here. Other sites are manual. Respect source restrictions and verify original records. Every AI import requires review and confirmation. Some research terminology remains in English. See README.md for privacy, source access and compatibility details.

Released under GPL-3.0-only. Third-party components retain their own licences.
