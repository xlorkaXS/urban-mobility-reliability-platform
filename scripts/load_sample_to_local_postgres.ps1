param(
    [int]$Port = 55432,
    [string]$Database = "urban_mobility",
    [string]$DbUser = "postgres",
    [string]$InputDir = "data/generated/sample_run"
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Resolve-Path (Join-Path $scriptDir "..")

$env:PGHOST = "127.0.0.1"
$env:PGPORT = "$Port"
$env:PGDATABASE = $Database
$env:PGUSER = $DbUser
$env:PGPASSWORD = ""

Write-Host "Loading sample data into PostgreSQL raw layer..."
& python (Join-Path $scriptDir "load_raw_to_postgres.py") `
    --input-dir (Join-Path $projectRoot $InputDir) `
    --init-schema `
    --truncate
