#requires -Version 7.0
# Resolve the selected configurations without starting services or reading private files.
$ErrorActionPreference = 'Stop'
Push-Location (Split-Path $PSScriptRoot -Parent)
try {
    foreach ($offset in 0,10000,20000,30000) {
        $TestStack = $offset -eq 10000
        $WokwiStack = $offset -eq 20000
        $DemoStack = $offset -eq 30000
        . ./scripts/LocalStack.ps1
        $expected = if ($WokwiStack) { 'iaq-p4b' } elseif ($DemoStack) { 'iaq-p6' } elseif ($TestStack) { 'iaq-test' } else { 'iaq-local' }
        if ($TestStack -and $env:IAQ_PHASE4A -ceq '1') { $expected = 'iaq-p4a' }
        if ($TestStack -and $env:IAQ_PHASE7 -ceq '1') { $expected = 'iaq-p7' }
        $directory = if ($DemoStack) { '.secrets/p6' } elseif ($TestStack) { '.secrets/test' } else { '.secrets' }
        if ($TestStack -and $env:IAQ_PHASE5 -eq '1') {
            $expected = 'iaq-p5'
            $directory = '.secrets/p5'
        }
        if ($compose[-1] -ne "$directory/compose.env") { throw "Wrong credentials for $expected" }
        $compose[-1] = '.env.example'
        $config = & docker @compose config --format json | ConvertFrom-Json
        if ($LASTEXITCODE -or $config.name -ne $expected) { throw "Wrong project: $expected" }
        foreach ($volume in 'postgres-data','mosquitto-data','dataprotection-keys') {
            if ($config.volumes.$volume.name -ne "${expected}_$volume") { throw "Shared volume: $volume" }
        }
        foreach ($name in 'backend','mosquitto') {
            $service = $config.services.$name
            $target = if ($name -eq 'backend') { 8443 } else { 8883 }
            $published = if ($expected -eq 'iaq-p5') {
                if ($name -eq 'backend') { 25443 } else { 25883 }
            } else { $offset + $target }
            $guidePort = if ($name -eq 'backend') { $httpsPort } else { $mqttPort }
            if ($guidePort -ne $published) { throw "Wrong access guide port for $name" }
            $port = $service.ports[0]
            if ($service.ports.Count -ne 1 -or $port.host_ip -ne '127.0.0.1' -or
                $port.target -ne $target -or $port.published -ne "$published") {
                throw "Unexpected port for $expected/$name"
            }
            $files = @($service.volumes | Where-Object { $_.target -like '/run/iaq/*' })
            if ($files.Count -lt 3) { throw "Missing private mounts for $name" }
            foreach ($file in $files) {
                $parent = (Split-Path $file.source).Replace('\','/')
                if (!$file.read_only -or !$parent.EndsWith("/$directory")) {
                    throw "Wrong private mount for $expected/$name"
                }
            }
        }
        Write-Host "PASS $expected isolation"
    }
} finally {
    Pop-Location
}
