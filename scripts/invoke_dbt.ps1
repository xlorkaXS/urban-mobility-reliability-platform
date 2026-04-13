param(
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$DbtArgs
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Resolve-Path (Join-Path $scriptDir "..")
$pythonExe = (Get-Command python).Source
$pythonDir = Split-Path -Parent $pythonExe
$dbtExe = Join-Path $pythonDir "Scripts\\dbt.exe"

if (-not (Test-Path $dbtExe)) {
    throw "dbt.exe was not found рядом с текущим python: $dbtExe"
}

if (-not $env:PGHOST) { $env:PGHOST = "127.0.0.1" }
if (-not $env:PGPORT) { $env:PGPORT = "55432" }
if (-not $env:PGDATABASE) { $env:PGDATABASE = "urban_mobility" }
if (-not $env:PGUSER) { $env:PGUSER = "postgres" }
if (-not $env:PGPASSWORD) { $env:PGPASSWORD = "" }

& $dbtExe @DbtArgs --project-dir (Join-Path $projectRoot "dbt") --profiles-dir (Join-Path $projectRoot "dbt")
