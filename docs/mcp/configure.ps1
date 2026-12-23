param(
 [Parameter(Mandatory)][string]$Project,
 [ValidateSet('Claude','Codex')][string]$Client='Claude',
 [string]$Executable=(Join-Path $PSScriptRoot '..\..\geneacheck-mcp.exe'),
 [switch]$Submit,[switch]$Living,[switch]$Reports
)
$ErrorActionPreference='Stop'
$exe=(Resolve-Path -LiteralPath $Executable).Path.Replace('\','/')
$file=(Resolve-Path -LiteralPath $Project).Path.Replace('\','/')
if ([IO.Path]::GetExtension($file) -ne '.gcs'){throw 'Expected .gcs'}
$parameters=@('--project',$file)
if($Submit){$parameters+='--submit'}
if($Living){$parameters+='--living'}
if($Reports){$parameters+='--reports'}
if($Client -eq 'Claude'){
 @{mcpServers=@{geneacheck=@{command=$exe;args=$parameters}}}|ConvertTo-Json -Depth 5
}else{
 '[mcp_servers.geneacheck]'
 'command = '+(ConvertTo-Json $exe -Compress)
 'args = '+(ConvertTo-Json $parameters -Compress)
 'startup_timeout_sec = 90'
 'tool_timeout_sec = 120'
}
