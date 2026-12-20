param([switch]$SkipDownloads, [switch]$SdkOnly)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path $PSScriptRoot -Parent
$toolsRoot = Join-Path $projectRoot '.tools'
$downloadRoot = Join-Path $toolsRoot 'downloads'
New-Item -ItemType Directory -Force -Path $toolsRoot,$downloadRoot | Out-Null
$ProgressPreference = 'SilentlyContinue'
function Get-ToolFile([string]$Url, [string]$Name) {
    $target = Join-Path $downloadRoot $Name
    if (!(Test-Path -LiteralPath $target)) {
        if ($SkipDownloads) {
            throw "Missing $target"
        }
        Write-Host "Downloading $Name from official distribution"
        $client = New-Object System.Net.WebClient
        try { $client.DownloadFile($Url, $target) } finally { $client.Dispose() }
    }
    return $target
}
$sdkZip = Get-ToolFile 'https://builds.dotnet.microsoft.com/dotnet/Sdk/10.0.404/dotnet-sdk-10.0.404-win-x64.zip' 'dotnet-sdk-10.0.404-win-x64.zip'
$expectedSdkHash = '330ddd2665b43cd2e428216a0d8ea1ac7bb19b5434fdc530e62010dc3b52823a620bf95489d628e1ed6f5122401793ee4887cca4a019122361a1231497f632ee'
if ((Get-FileHash -LiteralPath $sdkZip -Algorithm SHA512).Hash -ne $expectedSdkHash) {
    throw 'SDK SHA512 mismatch'
}
if (!(Test-Path -LiteralPath (Join-Path $toolsRoot 'dotnet\dotnet.exe'))) {
    New-Item -ItemType Directory -Force -Path (Join-Path $toolsRoot 'dotnet') | Out-Null
    tar.exe -xf $sdkZip -C (Join-Path $toolsRoot 'dotnet')
    if ($LASTEXITCODE) {
        throw 'SDK extraction failed'
    }
}
Write-Output 'SDK_READY'
if ($SdkOnly) { return }
$pgZip = Get-ToolFile 'https://get.enterprisedb.com/postgresql/postgresql-17.7-1-windows-x64-binaries.zip' 'postgresql-17.7-windows-x64.zip'
if (!(Test-Path -LiteralPath (Join-Path $toolsRoot 'pgsql\bin\postgres.exe'))) {
    tar.exe -xf $pgZip -C $toolsRoot
    if ($LASTEXITCODE) {
        throw 'PostgreSQL extraction failed'
    }
}
Write-Output 'POSTGRES_READY'
$brokerExe = Get-ToolFile 'https://mosquitto.org/files/binary/win64/mosquitto-2.0.22-install-windows-x64.exe' 'mosquitto-2.0.22.exe'
Write-Output "MOSQUITTO_ARCHIVE_READY: $brokerExe"
