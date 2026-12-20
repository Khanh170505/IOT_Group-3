#requires -Version 7.0
[CmdletBinding()]
param([switch]$WokwiStack, [switch]$DemoStack, [switch]$TestStack, [string]$DotnetPath, [string]$OpenSslPath)
$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot -Parent
. (Join-Path $PSScriptRoot 'LocalStack.ps1')
$secrets = Join-Path $root $privateDir
$env:DOTNET_CLI_HOME = Join-Path $root '.runtime/dotnet-home'
$env:DOTNET_SKIP_FIRST_TIME_EXPERIENCE = '1'
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$env:NUGET_PACKAGES = Join-Path $root '.runtime/nuget-packages'
$env:APPDATA = Join-Path $root '.runtime/appdata'
if (!$DotnetPath) {
    $portable = Join-Path $root '.tools/dotnet/dotnet.exe'
    $DotnetPath = if (Test-Path $portable) { $portable } else { (Get-Command dotnet -ErrorAction Stop).Source }
}
if (!$OpenSslPath) {
    $known = 'C:/msys64/ucrt64/bin/openssl.exe'
    $OpenSslPath = if (Test-Path $known) { $known } else { (Get-Command openssl -ErrorAction Stop).Source }
}
New-Item -ItemType Directory -Force $secrets | Out-Null
if (!(Test-Path (Join-Path $secrets 'credentials.json'))) {
    # A new password would lock out a surviving database. Query the actual engine
    # before the first generation; lack of engine access is never proof of no data.
    $docker = Get-Command docker -ErrorAction SilentlyContinue
    if (!$docker) {
        throw "Cannot prove this is a fresh database: Docker CLI unavailable. Start the intended Docker engine and retry; recover $privateDir from backup if it was lost."
    }
    & $docker.Source info --format '{{.ServerVersion}}' 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw 'Cannot prove this is a fresh database: Docker engine unavailable. Start Docker Desktop and retry; do not recreate credentials for surviving data.'
    }
    & $docker.Source volume inspect "${project}_postgres-data" --format '{{.Name}}' 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) {
        throw "PostgreSQL data volume exists but credentials.json is missing. Restore the original complete $privateDir backup; refusing password rotation. Existing data was preserved."
    }
    $knownVolumes = @(& $docker.Source volume ls --format '{{.Name}}' 2>$null)
    if ($LASTEXITCODE -ne 0) {
        throw 'Cannot inspect Docker volumes safely. Refusing credential generation until database state can be verified.'
    }
    if ($knownVolumes -contains "${project}_postgres-data") {
        throw "PostgreSQL data volume exists but credentials.json is missing. Restore the original $privateDir backup; refusing password rotation."
    }
}
if ($IsWindows -or $env:OS -eq 'Windows_NT') {
    $identity = [System.Security.Principal.WindowsIdentity]::GetCurrent().Name
    # Inheritance flags belong on the directory. Applying this recursively to
    # files can remove their inherited ACEs without adding usable file grants.
    & icacls $secrets /inheritance:r /grant:r "${identity}:(OI)(CI)F" 'SYSTEM:(OI)(CI)F' /Q | Out-Null
    if ($LASTEXITCODE -ne 0) {
        throw "Could not restrict $privateDir file permissions."
    }
    foreach ($privateFile in Get-ChildItem -LiteralPath $secrets -File -Force) {
        & icacls $privateFile.FullName /inheritance:r /grant:r "${identity}:F" 'SYSTEM:F' /Q | Out-Null
        if ($LASTEXITCODE -ne 0) {
            throw 'Could not set usable private-file permissions in .secrets.'
        }
    }
} else {
    & chmod 700 $secrets
}
& $DotnetPath restore (Join-Path $root 'simulator/SetupTool/SetupTool.csproj') --configfile (Join-Path $root 'simulator/NuGet.Config') --ignore-failed-sources
if ($LASTEXITCODE -ne 0) {
    throw 'Credential tool restore failed.'
}
& $DotnetPath run --no-restore --project (Join-Path $root 'simulator/SetupTool/SetupTool.csproj') -- $secrets $httpsPort $mqttPort
if ($LASTEXITCODE -ne 0) {
    throw 'Credential setup failed.'
}
$requiredCertificates = @('ca.crt','ca.key','server.crt','server.key')
$existing = @($requiredCertificates | Where-Object { Test-Path (Join-Path $secrets $_) })
if ($existing.Count -gt 0 -and $existing.Count -lt $requiredCertificates.Count) {
    throw "Partial certificate set detected. Recover $privateDir from backup; refusing silent CA/key rotation."
}
if ($existing.Count -eq 0) {
    $config = @'
[req]
distinguished_name = dn
prompt = no
[dn]
CN = IAQ simulation local server
[server]
basicConstraints = critical,CA:FALSE
keyUsage = critical,digitalSignature,keyEncipherment
extendedKeyUsage = serverAuth
subjectAltName = @san
[san]
DNS.1 = localhost
DNS.2 = host.wokwi.internal
DNS.3 = mosquitto
DNS.4 = backend
IP.1 = 127.0.0.1
'@
    $config | Set-Content (Join-Path $secrets 'openssl.cnf') -Encoding utf8
    & $OpenSslPath req -x509 -newkey rsa:3072 -sha256 -nodes -days 3650 -subj '/CN=IAQ simulation local CA' -addext 'basicConstraints=critical,CA:TRUE,pathlen:0' -addext 'keyUsage=critical,keyCertSign,cRLSign' -keyout (Join-Path $secrets 'ca.key') -out (Join-Path $secrets 'ca.crt') 2> (Join-Path $secrets 'certificate-setup.log')
    if ($LASTEXITCODE -ne 0) {
        throw "CA generation failed. See $privateDir/certificate-setup.log."
    }
    & $OpenSslPath req -new -newkey rsa:3072 -sha256 -nodes -config (Join-Path $secrets 'openssl.cnf') -keyout (Join-Path $secrets 'server.key') -out (Join-Path $secrets 'server.csr') 2>> (Join-Path $secrets 'certificate-setup.log')
    if ($LASTEXITCODE -ne 0) {
        throw 'Server key generation failed.'
    }
    & $OpenSslPath x509 -req -sha256 -days 365 -in (Join-Path $secrets 'server.csr') -CA (Join-Path $secrets 'ca.crt') -CAkey (Join-Path $secrets 'ca.key') -CAcreateserial -extfile (Join-Path $secrets 'openssl.cnf') -extensions server -out (Join-Path $secrets 'server.crt') 2>> (Join-Path $secrets 'certificate-setup.log')
    if ($LASTEXITCODE -ne 0) {
        throw 'Certificate signing failed.'
    }
}
foreach ($hostname in @('localhost','host.wokwi.internal','mosquitto','backend')) {
    & $OpenSslPath verify -CAfile (Join-Path $secrets 'ca.crt') -verify_hostname $hostname (Join-Path $secrets 'server.crt')
    if ($LASTEXITCODE -ne 0) {
        throw "Certificate verification failed for $hostname."
    }
}
& $OpenSslPath verify -CAfile (Join-Path $secrets 'ca.crt') -verify_ip 127.0.0.1 (Join-Path $secrets 'server.crt')
if ($LASTEXITCODE -ne 0) {
    throw 'Certificate verification failed for loopback IP.'
}
& $OpenSslPath x509 -checkend 604800 -noout -in (Join-Path $secrets 'server.crt') | Out-Null
if ($LASTEXITCODE -ne 0) {
    throw 'Server certificate expires within seven days. Arrange explicit renewal without replacing credentials or database.'
}
if (!($IsWindows -or $env:OS -eq 'Windows_NT')) {
    Get-ChildItem $secrets -File | ForEach-Object { & chmod 600 $_.FullName }
}
Write-Host "Setup verified for $project. Credentials remain private in $privateDir/ACCESS.md."
