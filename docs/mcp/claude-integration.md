# Claude Desktop on Windows

Use Settings → Developer → Edit Config where available. The [official local server guide](https://modelcontextprotocol.io/docs/develop/connect-local-servers) gives %APPDATA%\Claude\claude_desktop_config.json. Back up the file. Merge only the geneacheck entry under the existing mcpServers object. Replace both example paths. Use forward slashes or double backslashes in JSON.

~~~json
{
  "mcpServers": {
    "geneacheck": {
      "command": "D:/GeneaCheck Studio/geneacheck-mcp.exe",
      "args": [
        "--project",
        "D:/Family History/Zoë test.gcs"
      ]
    }
  }
}
~~~

For pending submissions append "--submit" to args. For reviewed historical reports append "--reports" only after a privacy assessment. Quit Claude fully and restart. Inspect local tools and ask for project_info on a synthetic copy. If the server is absent, check JSON syntax, enterprise policy and the application logs. No Claude session was verified here.
