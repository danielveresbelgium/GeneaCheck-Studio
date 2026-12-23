# Worked PowerShell session

Import examples\family.ged through Studio into Demo.gcs. All evidence below is synthetic. Work from the distribution folder. Give the agent the instructions in [AGENT.md](AGENT.md).

```powershell
$cli = '.\geneacheck-cli.exe'
$opts = @('--project', '.\Demo.gcs', '--format', 'json')
& $cli @opts project info
& $cli @opts person search "Zoë Hart" --birth 1830
& $cli @opts family parents "@A@"
& $cli @opts family spouses "@A@"
& $cli @opts research missing "@A@"
& $cli @opts research context "@A@" --objective Father
```

The absent parent link is a research question. The simulated agent reads the fictional register at page 3, compares Demo and 1830 and transcribes the explicit parent statement. In real work the external researcher must independently check authorization, source access, identity and conflicts. The CLI performs no retrieval.

```powershell
$file = '.\docs\cli\examples\discovery.json'
& $cli @opts research submit --file $file --dry-run
if ($LASTEXITCODE -ne 0) { throw 'Check validation' }
$result = & $cli @opts research submit --file $file | ConvertFrom-Json
if (!$result.ok) { throw $result.error.code }
& $cli @opts discovery preview $result.data.id
& $cli @opts discovery evidence $result.data.id
```

For Command Prompt, supply the file through stdin instead of the PowerShell validation step.

```bat
geneacheck-cli.exe --project Demo.gcs research submit --file - --dry-run --format json < docs\cli\examples\discovery.json
```

Reopen Demo.gcs in Studio. In Research Discoveries select the Pending proposal. Compare the excerpt and reference against the synthetic register. Only the human reviewer can verify, accept, examine the import preview and confirm import. Check the new parent and citation. Run family ancestors "@B@" --depth 2 and discovery status with the saved ID. Do not import these examples into real projects.
