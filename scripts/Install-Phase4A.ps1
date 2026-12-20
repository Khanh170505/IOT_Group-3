# Windows PowerShell bootstrap. Keep all downloads in this checkout.
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    & ./scripts/Get-PortableTools.ps1 -SdkOnly
    if (!(Test-Path .tools/pwsh/pwsh.exe)) {
        $zip = '.tools/pwsh.zip'
        curl.exe -fsSL --retry 2 https://github.com/PowerShell/PowerShell/releases/download/v7.5.4/PowerShell-7.5.4-win-x64.zip -o $zip
        if ($LASTEXITCODE -or (Get-FileHash $zip).Hash -ne 'B40D192AE95BA6CCC4CC362FF4E1B18CA6FB5055BEBBCD3920684E12701FA8F6') {
            throw 'PowerShell download failed or SHA256 mismatch'
        }
        New-Item -ItemType Directory -Force .tools/pwsh | Out-Null
        tar.exe -xf $zip -C .tools/pwsh
        if ($LASTEXITCODE) { throw 'PowerShell extraction failed' }
    }
    if (!(Test-Path .venv/Scripts/python.exe)) {
        python -m venv .venv
        if ($LASTEXITCODE) { throw 'Python environment creation failed' }
    }
    & .venv/Scripts/python.exe -m pip install -r tests/requirements.txt platformio==6.2.0 playwright==1.66.1 paho-mqtt==2.2.0 requests==2.34.2
    if ($LASTEXITCODE) { throw 'Python dependency installation failed' }
    $env:PLAYWRIGHT_BROWSERS_PATH = "$PWD\.tools\browser"
    & .venv/Scripts/python.exe -m playwright install chromium --only-shell
    if ($LASTEXITCODE) { throw 'Chromium installation failed' }
} finally {
    Pop-Location
}
