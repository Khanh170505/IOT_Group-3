#requires -Version 7.0
[CmdletBinding()]
param([switch]$SkipBuild)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
& (Join-Path $PSScriptRoot 'Initialize-Local.ps1')
if ($LASTEXITCODE -ne 0) {
    throw 'Initialization failed.'
}
Push-Location $root
try {
    & docker info --format '{{.ServerVersion}}' | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw 'Docker engine unavailable. Start Docker Desktop with Linux containers, then retry.'
    }
    & docker compose --env-file .secrets/compose.env config --quiet
    if ($LASTEXITCODE -ne 0) {
        throw 'Compose configuration invalid.'
    }
    $composeArgs = @('compose','--env-file','.secrets/compose.env','up','-d','--wait','--wait-timeout','180')
    if (!$SkipBuild) { $composeArgs += '--build' }
    & docker @composeArgs
    if ($LASTEXITCODE -ne 0) {
        throw 'Compose startup failed; inspect docker compose logs (do not print secret configuration).'
    }
    Write-Host 'Services started. Verify https://localhost:8443/healthz with .secrets/ca.crt before demo. Login details: .secrets/ACCESS.md.'
} finally {
    Pop-Location
}
