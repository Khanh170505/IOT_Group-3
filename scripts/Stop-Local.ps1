#requires -Version 7.0
[CmdletBinding()]
param([switch]$WokwiStack, [switch]$DemoStack, [switch]$TestStack)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. (Join-Path $PSScriptRoot 'LocalStack.ps1')
Push-Location $root
try {
    & docker @compose stop
    if ($LASTEXITCODE -ne 0) {
        throw 'Compose stop failed.'
    }
    Write-Host 'Services stopped. Containers, credentials and persistent data remain intact.'
} finally {
    Pop-Location
}
