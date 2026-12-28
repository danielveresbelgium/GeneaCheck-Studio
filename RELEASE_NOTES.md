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
