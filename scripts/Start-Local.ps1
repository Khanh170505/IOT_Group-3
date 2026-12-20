#requires -Version 7.0
[CmdletBinding()]
param([switch]$WokwiStack, [switch]$DemoStack, [switch]$TestStack, [switch]$SkipBuild)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. (Join-Path $PSScriptRoot 'LocalStack.ps1')
& (Join-Path $PSScriptRoot 'Initialize-Local.ps1') -TestStack:$TestStack -DemoStack:$DemoStack -WokwiStack:$WokwiStack
if ($LASTEXITCODE -ne 0) {
    throw 'Initialization failed.'
}
Push-Location $root
try {
    & docker info --format '{{.ServerVersion}}' | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw 'Docker engine unavailable. Start Docker Desktop with Linux containers, then retry.'
    }
    & docker @compose config --quiet
    if ($LASTEXITCODE -ne 0) {
        throw 'Compose configuration invalid.'
    }
    $composeArgs = $compose + @('up','-d','--wait','--wait-timeout','180')
    if (!$SkipBuild) { $composeArgs += '--build' }
    & docker @composeArgs
    if ($LASTEXITCODE -ne 0) {
        throw 'Compose startup failed; inspect docker compose logs (do not print secret configuration).'
    }
    Write-Host "$project started. Verify https://localhost:$httpsPort/healthz with $privateDir/ca.crt. Login details: $privateDir/ACCESS.md."
} finally {
    Pop-Location
}
