param(
    [int]$Port = 55432
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Resolve-Path (Join-Path $scriptDir "..")
$dataDir = Join-Path $projectRoot ".local\\postgres\\data"

if (-not (Test-Path (Join-Path $dataDir "PG_VERSION"))) {
    Write-Host "Local PostgreSQL cluster is not initialized."
    exit 0
}

& pg_isready -h 127.0.0.1 -p $Port | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Local PostgreSQL is not running on 127.0.0.1:$Port"
    exit 0
}

Write-Host "Stopping local PostgreSQL on 127.0.0.1:$Port"
& pg_ctl -D $dataDir stop | Out-Host
