# Development helper for Windows. Call it through scripts\dev.cmd from the repository root:
#   scripts\dev start           database up (+ tables and sample data if empty), SQL shell in a new tab, Flask here
#   scripts\dev db              SQL shell (psql) on the database
#   scripts\dev sql <file>      run a SQL file, e.g. scripts\dev sql db\sql\osman_catalog.sql
#   scripts\dev seed            recreate all tables and the sample data
#   scripts\dev test            smoke tests
#   scripts\dev stop            stop the database container (data is kept)
param(
    [ValidateSet("start", "db", "sql", "seed", "test", "stop", "help")]
    [string]$Command = "help",
    [string]$File
)
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot -Parent)   # repository root
$Psql = "docker exec -it tabletop_db psql -U tabletop -d tabletop"

function Wait-Database {
    Write-Host "Waiting for PostgreSQL ..."
    for ($i = 0; $i -lt 30; $i++) {
        docker exec tabletop_db pg_isready -U tabletop -d tabletop *> $null
        if ($LASTEXITCODE -eq 0) { return }
        Start-Sleep -Seconds 1
    }
    throw "PostgreSQL did not start. Is Docker Desktop running?"
}

function Test-Tables {
    $r = docker exec tabletop_db psql -U tabletop -d tabletop -Atc "SELECT to_regclass('public.users') IS NOT NULL"
    return ($r -eq "t")
}

switch ($Command) {
    "start" {
        if (-not (Test-Path .env)) { Copy-Item app\.env.example .env; Write-Host "Created .env from app/.env.example" }
        docker compose -f db/docker-compose.yml up -d
        if ($LASTEXITCODE -ne 0) { throw "docker compose failed. Is Docker Desktop running?" }
        Wait-Database
        if (-not (Test-Tables)) { python db/seed.py; if ($LASTEXITCODE -ne 0) { throw "seed failed" } }
        # SQL shell in a second tab (Windows Terminal) or a second window.
        if (Get-Command wt -ErrorAction SilentlyContinue) {
            wt -w 0 new-tab --title "psql" powershell -NoExit -Command $Psql
        } else {
            Start-Process powershell -ArgumentList "-NoExit", "-Command", $Psql
        }
        Write-Host "App: http://127.0.0.1:5000   (Ctrl+C stops the app, the database keeps running)"
        python -m app
    }
    "db"   { Invoke-Expression $Psql }
    "sql"  {
        if (-not $File -or -not (Test-Path $File)) { Write-Host "Usage: scripts\dev sql db\sql\<file>.sql"; exit 1 }
        # cmd keeps the file's UTF-8 bytes unchanged (Turkish characters).
        cmd /c "docker exec -i tabletop_db psql -U tabletop -d tabletop < `"$File`""
    }
    "seed" { python db/seed.py }
    "test" { python -m pytest }
    "stop" { docker compose -f db/docker-compose.yml stop }
    "help" { Get-Content $PSCommandPath | Select-Object -Skip 1 -First 6 | ForEach-Object { $_ -replace '^# ?', '' } }
}
