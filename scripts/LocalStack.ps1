# Shared by initialization, start and stop. Pin both project and files.
$project = if ($TestStack) { 'iaq-test' } else { 'iaq-local' }
$privateDir = if ($TestStack) { '.secrets/test' } else { '.secrets' }
$httpsPort = if ($TestStack) { 18443 } else { 8443 }
$mqttPort = if ($TestStack) { 18883 } else { 8883 }
$compose = @('compose','-p',$project,'-f','compose.yaml')
if ($TestStack) { $compose += @('-f','compose.test.yaml') }
$compose += @('--env-file',"$privateDir/compose.env")
if ($TestStack -and $env:IAQ_PHASE5 -eq '1') {
    $project = 'iaq-p5'
    $privateDir = '.secrets/p5'
    $httpsPort = 25443
    $mqttPort = 25883
    $compose = @('compose','-p',$project,'-f','compose.yaml','-f','compose.p5.yaml','--env-file',"$privateDir/compose.env")
}
