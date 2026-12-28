# One process per local project

For a generic MCP host set transport to stdio, executable to the absolute path and arguments to individual strings. For example in PowerShell:

~~~powershell
& 'D:/GeneaCheck Studio/geneacheck-mcp.exe' --project 'D:/Family History/Zoë test.gcs'
~~~

The example waits for protocol input. In normal use let the host launch it. No shell is needed. Use UTF-8. Never pass a project from a prompt.

| Startup option | Effect |
|---|---|
| --project PATH | Required absolute local .gcs path. No UNC, links, alternate streams or parent traversal. |
| --submit | Allow a pending proposal on a writable project. Omit for read-only access including dry runs. |
| --privacy MODE | strict, historical or unrestricted. Defaults to the saved policy. |
| --living | Legacy unrestricted access. Overrides --privacy and the profile. |
| --reports | Allow free-text reports, objectives, source titles and citation pages. May disclose third parties. |

Append each desired flag as its own argument after the path. Changing projects or permissions requires restarting with a new host configuration. Set generous startup and tool timeouts for large trees. Example generator:

~~~powershell
.\configure.ps1 -Project 'D:/Family History/Zoë test.gcs' -Client Codex -Submit
~~~

The script prints a snippet. Omit -Submit for read-only access. Optional switches -Reports and -Living are independent. Set -Executable if the folder layout differs. Inspect the output and merge it manually.
