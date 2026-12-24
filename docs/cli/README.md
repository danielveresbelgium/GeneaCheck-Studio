# GeneaCheck CLI 1.0.1 · Core API v1

Keep all three executables, _internal and locales together. Open PowerShell in the extracted GeneaCheck directory as a normal user. Commands run once and close their session. There is no background provider or project selection. Use quoted paths and IDs in both shells.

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
