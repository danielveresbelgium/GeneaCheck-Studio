# GeneaCheck Studio 1.0.8 · Local MCP

Access level and privacy are separate. Save the project’s [access level](configuration.md) in Studio. The [privacy profile](privacy.md) determines which people can be disclosed.

Open **Privacy & Research** in Studio settings. Choose a mode, inspect excluded people and reasons locally, then save. Restart MCP and check `project_info` for `privacy_mode` and `age_threshold`. The Windows profile stores this choice across projects. It does not change GEDCOM records.

* **Strict privacy** (`strict`) requires recorded death or qualifying burial evidence. Check empty DEAT tags, which count as death unless contradicted by DEAT N.
* **Historical research** (`historical`) also admits presumed deaths. The latest possible birth, baptism or christening must be at least 120 years ago by default (adjustable from 1 to 999). For a year alone, count from December 31. Unknown and potentially living people stay hidden.
* **Unrestricted local research** (`unrestricted`) includes living and unknown people. An MCP host can forward results to cloud services. Use only with permission and a trusted client.

First launch with empty Studio settings initializes historical mode. Existing profiles without a policy start in strict mode. Missing or invalid settings fall back to strict when read. Pin `--privacy strict` for sensitive projects and remove legacy `--living`. For branch tools, both the saved privacy policy and the server filter must allow all affected people. Review free text separately because partial names and indirect clues can remain.

Use a compatible desktop client to ask focused questions about one project. Studio retains the decision to accept or import a discovery. Start with a synthetic project.

1. [Install](installation.md) and [choose permissions](configuration.md).
2. Review [privacy](privacy.md) and [security](security.md) with the project owner.
3. Use [Studio settings](configuration.md) for Unsloth Desktop or configure [Codex](codex-integration.md), [Claude Desktop](claude-integration.md) or another local stdio host.
4. Check [tools](tools.md), [examples](examples.md) and the [research workflow](research-workflow.md). Give your agent [these instructions](AGENT.md).
5. Consult [troubleshooting](troubleshooting.md) or the [architecture](architecture.md).

No account or network is required by this server.

[Unsloth Desktop en onderzoeksopdrachten](onderzoek-102.md) · 18 default tools, four extra reads with --reports, one optional submission with --submit. [Edit Mode](configuration.md) also offers branch preview and locally confirmed deletion.

## Legacy project input

Studio, CLI and MCP share project decoding. ANSEL is distinct from Windows-1252 (ANSI, CP1252 or WINDOWS-1252). Resolve encoding errors and header conflicts interactively in Studio before opening the project here. No new permissions or conversion commands are granted. A research privacy profile does not filter a full GEDCOM file.
