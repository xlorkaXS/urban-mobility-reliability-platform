param(
    [int]$Port = 55432,
    [string]$Database = "urban_mobility",
    [string]$DbUser = "postgres"
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$projectRoot = Resolve-Path (Join-Path $scriptDir "..")
$baseDir = Join-Path $projectRoot ".local\\postgres"
$dataDir = Join-Path $baseDir "data"
$logDir = Join-Path $baseDir "logs"
$logFile = Join-Path $logDir "postgres.log"

New-Item -ItemType Directory -Force -Path $baseDir, $logDir | Out-Null

if (-not (Test-Path (Join-Path $dataDir "PG_VERSION"))) {
    Write-Host "Initializing local PostgreSQL cluster in $dataDir"
    & initdb -D $dataDir -U $DbUser -A trust --encoding=UTF8 | Out-Host
}

& pg_isready -h 127.0.0.1 -p $Port | Out-Null
if ($LASTEXITCODE -ne 0) {
    Write-Host "Starting local PostgreSQL on 127.0.0.1:$Port"
    & pg_ctl -D $dataDir -l $logFile -o "-p $Port -h 127.0.0.1" start | Out-Host
    Start-Sleep -Seconds 2
}

& pg_isready -h 127.0.0.1 -p $Port | Out-Host
if ($LASTEXITCODE -ne 0) {
    throw "Local PostgreSQL failed to start. Check $logFile"
}

$databaseExists = (& psql -h 127.0.0.1 -p $Port -U $DbUser -d postgres -tAc "select 1 from pg_database where datname = '$Database';" | Out-String).Trim()
if ($LASTEXITCODE -ne 0) {
    throw "Failed to query PostgreSQL system catalog."
}

if ($databaseExists -ne "1") {
    Write-Host "Creating database $Database"
    & createdb -h 127.0.0.1 -p $Port -U $DbUser $Database
}

Write-Host ""
Write-Host "Local PostgreSQL is ready."
Write-Host "Host: 127.0.0.1"
Write-Host "Port: $Port"
Write-Host "Database: $Database"
Write-Host "User: $DbUser"
Write-Host ""
Write-Host "Suggested env vars for current shell:"
Write-Host "`$env:PGHOST='127.0.0.1'"
Write-Host "`$env:PGPORT='$Port'"
Write-Host "`$env:PGDATABASE='$Database'"
Write-Host "`$env:PGUSER='$DbUser'"
Write-Host "`$env:PGPASSWORD=''"
