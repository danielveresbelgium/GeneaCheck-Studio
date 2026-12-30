# Disclosure choices

## Privacy and research

Open **Privacy & Research** in Studio settings. Choose a mode, inspect excluded people and reasons locally, then save. Restart MCP and check `project_info` for `privacy_mode` and `age_threshold`. The Windows profile stores this choice across projects. It does not change GEDCOM records.

* **Strict privacy** (`strict`) requires recorded death or qualifying burial evidence. Check empty DEAT tags, which count as death unless contradicted by DEAT N.
* **Historical research** (`historical`) also admits presumed deaths. The latest possible birth, baptism or christening must be at least 120 years ago by default (adjustable from 1 to 999). For a year alone, count from December 31. Unknown and potentially living people stay hidden.
* **Unrestricted local research** (`unrestricted`) includes living and unknown people. An MCP host can forward results to cloud services. Use only with permission and a trusted client.

First launch with empty Studio settings initializes historical mode. Existing profiles without a policy start in strict mode. Missing or invalid settings fall back to strict when read. Pin `--privacy strict` for sensitive projects and remove legacy `--living`. For branch tools, both the saved privacy policy and the server filter must allow all affected people. Review free text separately because partial names and indirect clues can remain.

The shared Core policy classifies people as deceased, presumed deceased, potentially living or unknown. Studio shows ambiguous IDs and exclusions locally. Filtered queries limit family members, citations, sources, validation results, discoveries and research context. Matching hidden names and IDs are masked in returned text. This is a safeguard, not guaranteed anonymization. Report exports retain separate masking controls and use strict classification when research is unrestricted.

MCP accepts `--privacy strict`, `--privacy historical` or `--privacy unrestricted` for one process. With no override it reads the saved profile at startup. The legacy `--living` switch remains equivalent to unrestricted access for ordinary reads even alongside an explicit mode. Branch tools still enforce the saved privacy policy, including people linked through boundary families. Report and submission permissions remain independent. CLI project info exposes the policy. The CLI accepts `--local-full` for local inspection outside the research command group.


Only enable `--reports` after screening free text. Treat client logs and saved submissions as sensitive. The local exclusion list is unavailable through MCP.
