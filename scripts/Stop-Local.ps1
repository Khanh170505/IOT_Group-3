#requires -Version 7.0
[CmdletBinding()]
param()
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
Push-Location $root
try {
    & docker compose --env-file .secrets/compose.env stop
    if ($LASTEXITCODE -ne 0) {
        throw 'Compose stop failed.'
    }
    Write-Host 'Services stopped. Containers, credentials and persistent data remain intact.'
} finally {
    Pop-Location
}
