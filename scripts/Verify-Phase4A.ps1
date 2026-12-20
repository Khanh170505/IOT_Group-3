#requires -Version 7.0
# Run in a dedicated checkout in a new pwsh process. See VERIFICATION.md.
param([ValidateSet('All','Build','Stack')] [string]$Stage = 'All')
$ErrorActionPreference = 'Stop'
$PSNativeCommandUseErrorActionPreference = $true
Set-Location (Split-Path $PSScriptRoot -Parent)
$env:DOTNET_ROOT = "$PWD\.tools\dotnet"
$env:PATH = "$env:DOTNET_ROOT;$env:PATH"
$env:DOTNET_CLI_HOME = "$PWD\.runtime\dotnet-home"
$env:NUGET_PACKAGES = "$PWD\.runtime\nuget-packages"
$env:DOTNET_CLI_TELEMETRY_OPTOUT = '1'
$env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.tools\browser"
$env:IAQ_PHASE4A = '1'
# The Python suites use assertions. Keep Compose credentials local to --env-file.
$env:PYTHONOPTIMIZE = '0'
foreach ($key in 'POSTGRES_PASSWORD','AUTH_USERNAME','AUTH_PASSWORD_HASH','MQTT_BACKEND_PASSWORD') {
    [Environment]::SetEnvironmentVariable($key, $null, 'Process')
}
$python = "$PWD\.venv\Scripts\python.exe"
$shell = "$PWD\.tools\pwsh\pwsh.exe"

if ($Stage -ne 'Stack') {
    dotnet build backend/Iaq.Api
    dotnet build simulator/Iaq.Publisher
    dotnet build simulator/SetupTool
    dotnet test tests/Iaq.Tests
    dotnet run --project simulator/BufferChecks

    # Compile HEAD with inert placeholders. Never copy a working secrets.h.
    $dir = ".tools/fw-$(git rev-parse --short HEAD:firmware)"
    New-Item -ItemType Directory -Force $dir | Out-Null
    git archive --format=tar --output=.tools/firmware.tar HEAD:firmware
    tar.exe -xf .tools/firmware.tar -C $dir
    (Get-Content "$dir/include/secrets.h.example" -Raw).Replace('MQTT_PORT = 8883;', 'MQTT_PORT = 18883;') |
        Set-Content "$dir/include/secrets.h" -Encoding utf8
    # GCC 8.4 failed to spawn cc1plus under the full Windows worktree path.
    $drive = 81..90 | ForEach-Object { "$([char]$_):" } |
        Where-Object { !(Test-Path "$_\") } | Select-Object -First 1
    if (!$drive) { throw 'No free drive letter in Q through Z for PlatformIO' }
    subst.exe $drive $PWD.Path
    try {
        $env:PLATFORMIO_CORE_DIR = "$drive\.tools\pio"
        & "$drive\.venv\Scripts\python.exe" -m platformio run -d "$drive\$dir" -j 4
    } finally {
        subst.exe $drive /D
    }
}
if ($Stage -eq 'Build') { return }

function Test-PhaseHealth {
    & $python -c "import requests; s=requests.Session(); s.trust_env=False; r=s.get('https://localhost:18443/healthz',verify='.secrets/test/ca.crt',timeout=10); r.raise_for_status(); h=r.json(); assert h['status']=='ok' and h['database'] and h['mqtt']; print(h)"
}

& $shell -NoProfile -File tests/Verify-StackIsolation.ps1
& $python -c "import sys; sys.path.insert(0,'scripts'); import test_stack as t; assert t.COMPOSE[3]=='iaq-p4a' and t.MQTT_PORT==18883 and t.URL=='https://localhost:18443'"
$containers = @(docker ps -aq --filter label=com.docker.compose.project=iaq-p4a)
foreach ($id in $containers) {
    $labels = docker inspect --format '{{json .Config.Labels}}' $id | ConvertFrom-Json
    if ($labels.'com.docker.compose.project.working_dir' -ne $PWD.Path) {
        throw 'Another checkout owns iaq-p4a'
    }
}
if (!$containers.Count -and ((Test-Path .secrets/test) -or
    (docker volume ls -q --filter name=^iaq-p4a_))) {
    throw 'Unmatched test credentials or volumes. Verify ownership before reuse.'
}
& $python -c "import socket; a,b=socket.socket(),socket.socket(); a.bind(('127.0.0.1',18443)); b.bind(('127.0.0.1',18883))"
try {
    & $shell -NoProfile -File scripts/Start-Local.ps1 -TestStack
    Test-PhaseHealth
    & $python scripts/verify_timing.py
    & $python scripts/verify_integration.py
    & $python tests/browser_smoke.py
    & $python tests/ui_polish_smoke.py
    & $python scripts/verify_integration.py --faults
    & $python scripts/verify_persistence.py
    & $shell -NoProfile -File scripts/Start-Local.ps1 -TestStack -SkipBuild
    Test-PhaseHealth
} finally {
    if (Test-Path .secrets/test/compose.env) {
        & $shell -NoProfile -File scripts/Stop-Local.ps1 -TestStack
    }
}
