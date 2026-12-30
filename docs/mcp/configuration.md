# One process per local project

For a generic MCP host set transport to stdio, executable to the absolute path and arguments to individual strings. For example in PowerShell:

~~~powershell
& 'D:/GeneaCheck Studio/geneacheck-mcp.exe' --project 'D:/Family History/Zoë test.gcs'
~~~

The example waits for protocol input. In normal use let the host launch it. No shell is needed. Use UTF-8. Never pass a project from a prompt.

| Startup option | Effect |
|---|---|
| --project PATH | Required absolute local .gcs path. No UNC, links, alternate streams or parent traversal. |
| --submit | Request Research Mode for pending proposals. Existing explicit opt-in still works until Studio saves a policy for this project. |
| --edit | Request Edit Mode. Requires a saved Edit policy. Adds pending proposals and locally confirmed family branch deletion. |
| --privacy MODE | strict, historical or unrestricted. Defaults to the saved policy. |
| --living | Legacy unrestricted access. Overrides --privacy and the profile. |
| --reports | Allow free-text reports, objectives, source titles and citation pages. May disclose third parties. |

Open **Settings → Connect an AI client (MCP)**, check the project path, choose Read-only, Research Mode or Edit Mode and save project access. Copy the generated configuration, restart the host and verify `project_info.access_mode`. Omit both write flags for read-only use. Saving Read-only overrides legacy `--submit`. Saving a policy invalidates previous write sessions. Changes never grant extra rights to a running session. After replacing a project file, review and save access again.

Keep the same project open in Studio for branch execution. Close other dialogs first. Allow at least 120 seconds for the client call. Review the locked options, people and links in Studio. Cancel is the default. After a timeout, check Studio history before making another request.

Append each desired flag as its own argument after the path. Example generator:

~~~powershell
.\configure.ps1 -Project 'D:/Family History/Zoë test.gcs' -Client Codex -Submit
~~~

The script prints a snippet. Omit -Submit for read-only access. Optional switches -Reports and -Living are independent. Set -Executable if the folder layout differs. Inspect the output and merge it manually.
