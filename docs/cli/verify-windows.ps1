# Run from a PowerShell prompt on a Windows x64 test machine after extracting the distribution.
param([string]$Distribution = (Join-Path $PSScriptRoot '..\..\'))
$ErrorActionPreference = 'Stop'
$root = (Resolve-Path -LiteralPath $Distribution).Path
$cli = Join-Path $root 'geneacheck-cli.exe'
$before = $env:Path
$homeBefore = $env:PYTHONHOME
$modulesBefore = $env:PYTHONPATH
$encodingBefore = [Console]::OutputEncoding
$testRoot = New-Item -ItemType Directory -Path (Join-Path $env:TEMP ("GeneaCheck Zoë " + [guid]::NewGuid()))
Push-Location -LiteralPath $testRoot.FullName
try {
    [Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    $env:Path = "$env:SystemRoot\System32;$env:SystemRoot"
    $env:PYTHONHOME = $null
    $env:PYTHONPATH = $null
    if (Get-Command python.exe -ErrorAction SilentlyContinue) { throw 'Python still on PATH' }
    $version = & $cli --format json --version | ConvertFrom-Json
    if ($LASTEXITCODE -or $version.api -ne 1) { throw 'Version failed' }
    $project = 'Zoë sample.gcs'
    $result = & $cli --project $project project create --name 'Zoë Hart' --format json | ConvertFrom-Json
    if ($LASTEXITCODE -or $result.data.metadata.name -ne 'Zoë Hart') { throw 'PowerShell creation failed' }
    $env:Path = "$root;$env:Path"
    $result = & "$env:SystemRoot\System32\cmd.exe" /d /s /c 'geneacheck-cli.exe --project "Zoë sample.gcs" project info --format json' | ConvertFrom-Json
    if ($LASTEXITCODE -or $result.data.metadata.name -ne 'Zoë Hart') { throw 'Command Prompt inspection failed' }
    $result = & $cli --project $project project integrity --format json | ConvertFrom-Json
    if ($LASTEXITCODE -or !$result.data.valid) { throw 'Integrity failed' }
    Write-Output "PASS $($version.version) PowerShell and cmd.exe, UTF-8 project and metadata, integrity, isolated PATH. Synthetic files in $testRoot"
} finally {
    Pop-Location
    $env:Path = $before
    $env:PYTHONHOME = $homeBefore
    $env:PYTHONPATH = $modulesBefore
    
    [Console]::OutputEncoding = $encodingBefore
}

