# First family in GeneaCheck Studio 1.0.8

## Installation

Choose setup or portable ZIP on the [latest stable release](https://github.com/danielveresbelgium/GeneaCheck-Studio/releases/latest). Verify against `SHA256SUMS.txt` and follow the [installation and SmartScreen instructions](USER_GUIDE.md#installation-and-updates). Check the signing status in the release notes.

## Privacy before research

Open **Privacy & Research** in Studio settings. Choose a mode, inspect excluded people and reasons locally, then save. Restart MCP and check `project_info` for `privacy_mode` and `age_threshold`. The Windows profile stores this choice across projects. It does not change GEDCOM records.

* **Strict privacy** (`strict`) requires recorded death or qualifying burial evidence. Check empty DEAT tags, which count as death unless contradicted by DEAT N.
* **Historical research** (`historical`) also admits presumed deaths. The latest possible birth, baptism or christening must be at least 120 years ago by default (adjustable from 1 to 999). For a year alone, count from December 31. Unknown and potentially living people stay hidden.
* **Unrestricted local research** (`unrestricted`) includes living and unknown people. An MCP host can forward results to cloud services. Use only with permission and a trusted client.

First launch with empty Studio settings initializes historical mode. Existing profiles without a policy start in strict mode. Missing or invalid settings fall back to strict when read. Pin `--privacy strict` for sensitive projects and remove legacy `--living`. For branch tools, both the saved privacy policy and the server filter must allow all affected people. Review free text separately because partial names and indirect clues can remain.

## First project

1. Start GeneaCheck Studio. Keep a separate copy of your original records.
2. Choose New Project, give it a name and a local folder, then Add First Person. Or choose Open GEDCOM and save a new .gcs project. Practice with docs/cli/examples/family.ged.
3. Select People or Families to correct names and dates. Use Family Tree to check parents. Under Sources record the archive reference and cite the fact. Keep linked documents in place.
4. Choose Run checks. Open Findings and Duplicates. Compare evidence before changing anything. Use Undo or Redo for individual revisions. Save Project and reopen it to check your work.
5. In Discoveries, compare each proposal with the original document. Reject unsupported claims or leave them pending. Acceptance and import are separate. Check the preview and verify the target before confirming. AI is optional and can be wrong.
6. In Settings create a manual backup. Use Export & Reports with a new filename. GEDCOM is an exchange copy and omits project history and review data.

## Recovery

After interruption close other sessions, preserve the project folder including sidecars and reopen normally. If locked, wait for the other operation. Never delete lock or journal files. In Settings → Backups open Manage backups, verify the selected copy and restore to a fresh filename. Inspect people, sources, history and documents before resuming. Keep the original and the protective copy. If the project cannot open, preserve the whole backup set and request help. Keep linked originals and an independent offline copy separately.

[Optional AI connections](README.md) · [Full guide](USER_GUIDE.md)
