# Shared by initialization, start and stop. Pin both project and files.
$project = if ($TestStack) { 'iaq-test' } else { 'iaq-local' }
if ($TestStack -and $env:IAQ_PHASE4A -ceq '1') { $project = 'iaq-p4a' }
$privateDir = if ($TestStack) { '.secrets/test' } else { '.secrets' }
$httpsPort = if ($TestStack) { 18443 } else { 8443 }
$mqttPort = if ($TestStack) { 18883 } else { 8883 }
$compose = @('compose','-p',$project,'-f','compose.yaml')
if ($TestStack) { $compose += @('-f','compose.test.yaml') }
$compose += @('--env-file',"$privateDir/compose.env")
