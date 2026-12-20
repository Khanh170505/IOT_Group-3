"""Prepare a disposable Wokwi test build without changing firmware sources."""
from pathlib import Path
import shutil

root = Path(__file__).resolve().parents[1]
src = root / 'firmware'
out = root / '.runtime' / 'wokwi-r5'
out.mkdir(mode=0o700, parents=True, exist_ok=True)
(out / 'src').mkdir(exist_ok=True)
(out / 'include').mkdir(exist_ok=True)
for name in ['platformio.ini', 'diagram.json', 'include/secrets.h']:
    shutil.copy2(src / name, out / name)
if '18883;' not in (out / 'include/secrets.h').read_text():
    raise ValueError('Use iaq-test credentials')
(out / 'wokwi.toml').write_text((src / 'wokwi.toml').read_text() + '\nrfc2217ServerPort = 44005\n')
code = (src / 'src/main.cpp').read_text()
def inject(marker, extra):
    global code
    assert code.count(marker) == 1, marker
    code = code.replace(marker, extra + marker)

inject('void handleAck(', 'bool dropOnce = false;\n')
inject('      pendingQueue.erase(pendingQueue.begin() + i);', '''
      if (dropOnce) {
        dropOnce = false;
        logEvent("test_ack_lost", String(repId));
        return;
      }
''')
inject('  if (cmd == "normal"', '''
  if (cmd == "loseack") { dropOnce = true; cmd = "normal"; }
  if (cmd == "wifiout") {
    WiFi.setAutoReconnect(false);
    WiFi.disconnect();
    delay(6500);
    WiFi.begin(WIFI_SSID, WIFI_PASS);
    return;
  }
  if (cmd == "lower" || cmd == "upper" || cmd == "below" ||
      cmd == "minimum" || cmd == "maximum" || cmd == "outside") {
    PendingReport r = createSampleFromScenario("normal");
    if (cmd == "lower") { r.temperatureC=18; r.humidityRh=30; }
    if (cmd == "upper") { r.temperatureC=30; r.humidityRh=70; r.eco2Ppm=1000; r.aqi=3; }
    if (cmd == "below") { r.temperatureC=17; r.humidityRh=29; }
    if (cmd == "minimum") { r.temperatureC=-40; r.humidityRh=0; r.eco2Ppm=400; r.aqi=1; }
    if (cmd == "maximum") { r.temperatureC=85; r.humidityRh=100; r.eco2Ppm=65000; r.aqi=5; }
    if (cmd == "outside") { r.aqi=6; publishReport(r,false); return; }
    enqueueReport(r);
    publishReport(pendingQueue.back(),false);
    return;
  }
''')
(out / 'src/main.cpp').write_text(code)
