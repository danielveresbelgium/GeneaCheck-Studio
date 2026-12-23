# Codex CLI and Desktop

Consult the [official configuration reference](https://developers.openai.com/codex/mcp/). Back up your configuration first. Merge this unique server table into your user config.toml (normally ~/.codex/config.toml). If using Desktop with shared configuration, open MCP settings and check that the server appears. Never duplicate a table or replace other entries.

~~~toml
[mcp_servers.geneacheck]
command = "D:/GeneaCheck Studio/geneacheck-mcp.exe"
args = ["--project", "D:/Family History/Zoë test.gcs"]
startup_timeout_sec = 90
tool_timeout_sec = 120
~~~

For pending submissions replace only the args line with

~~~toml
args = ["--project", "D:/Family History/Zoë test.gcs", "--submit"]
~~~

Restart the client. Check codex mcp list and /mcp in CLI, then ask for project_info and a synthetic search. Keep tool approval prompts enabled. Model calls may send data outside your computer. An app-server test covers the local client connection. Desktop interaction and cloud model behavior require separate testing.
