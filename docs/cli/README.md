# GeneaCheck CLI 1.0.7 · Core API v1

Keep all three executables, _internal and locales together. Open PowerShell in the installed or extracted GeneaCheck directory as a normal user. Commands run once and close their session. There is no background provider or project selection. Use quoted paths and IDs in both shells.

```powershell
.\geneacheck-cli.exe --help
.\geneacheck-cli.exe --version
.\geneacheck-cli.exe capabilities --format json
.\geneacheck-cli.exe --project ".\New tree.gcs" project create --name "Example"
.\geneacheck-cli.exe --project ".\New tree.gcs" project info --lang nl
```

For a populated example, import [the synthetic GEDCOM](examples/family.ged) in Studio into a separate new Demo.gcs. Close the project before the walkthrough. Use only a disposable copy.

- [Commands and filters](commands.md)
- [Machine contract and exit codes](json-output.md)
- [Submission format](research-submissions.md)
- [Permissions and privacy](permissions.md)
- [Writer coordination](project-locking.md)
- [Agent walkthrough](codex-integration.md) and [reusable instructions](AGENT.md)

GPL-3.0-only. From source, run python cli.py in the repository root with the development environment. Build.bat produces the Windows x64 folder.

## 1.0.1 additions

Person search accepts --fuzzy 0.85 for optional spelling similarity. Research context accepts --depth 1 or 2. JSON submission failures retain exit codes and error.code with additive error.issues. Discovery history includes evidence_grade, review_status and import_status. See [MCP](../mcp/README.md) and [external input](../mcp/submission.schema.json).

## Local access

Open **Privacy & Research** in Studio settings. Choose a mode, inspect excluded people and reasons locally, then save. Run `project info` again and check its output for `privacy_mode` and `age_threshold`. The Windows profile stores this choice across projects. It does not change GEDCOM records.

* **Strict privacy** (`strict`) requires recorded death or qualifying burial evidence. Check empty DEAT tags, which count as death unless contradicted by DEAT N.
* **Historical research** (`historical`) also admits presumed deaths. The latest possible birth, baptism or christening must be at least 120 years ago by default (adjustable from 1 to 999). For a year alone, count from December 31. Unknown and potentially living people stay hidden.
* **Unrestricted local research** (`unrestricted`) includes living and unknown people. An MCP host can forward results to cloud services. Use only with permission and a trusted client.

First launch with empty Studio settings initializes historical mode. Existing profiles without a policy start in strict mode. Missing or invalid settings fall back to strict when read. Choose strict privacy in Studio for sensitive projects. Check the effective profile with the CLI command `project info`. Review free text separately because partial names and indirect clues can remain.

Use the global `--local-full` switch only for authorized local inspection. The research group rejects this override.

## Legacy project input

Studio, CLI and MCP share project decoding. ANSEL is distinct from Windows-1252 (ANSI, CP1252 or WINDOWS-1252). Resolve encoding errors and header conflicts interactively in Studio before opening the project here. No new permissions or conversion commands are granted. A research privacy profile does not filter a full GEDCOM file.
