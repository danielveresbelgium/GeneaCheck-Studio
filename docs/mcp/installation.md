# Windows x64 installation

Verify the downloaded ZIP with Get-FileHash -Algorithm SHA256 and compare the sidecar. Extract the entire folder to a user-readable directory. Keep GeneaCheck.exe, geneacheck-cli.exe, geneacheck-mcp.exe, _internal, locales and docs together. No separate Python or service installation is required. Start Studio normally. The client launches its own server process.

For an offline rehearsal import [family.ged](../cli/examples/family.ged) in Studio and save as a new local project, then close Studio. Run the [configuration generator](configure.ps1) from PowerShell or adapt the examples manually. Check project_info and verify revision and record counts before authorizing writes. Remove only the new entry from your host and restart it to disconnect.

Source builders use Python 3.13 x64, Install.bat and Build.bat from the source root. The build target is dist/0.9.3/GeneaCheck. Run validate_translations.py and python -m unittest discover -s tests. Set FROZEN_MCP=1 and FROZEN_CLI=1 to exercise packaged adapters.
