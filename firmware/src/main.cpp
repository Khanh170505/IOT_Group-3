#include <Arduino.h>
#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <MQTT.h>
#include <ArduinoJson.h>
#include <time.h>
#include <vector>
#include "secrets.h"

// ================= CONFIG =================
static const size_t MAX_QUEUE_SIZE = 60;
static const uint32_t SAMPLE_INTERVAL_MS = 60000;
static const uint32_t RECONNECT_INTERVAL_MS = 5000;
static const uint32_t RETRY_INTERVAL_MS = 5000;

// Topics dynamiques
String topicTelemetry;
String topicAck;
String topicCommand;
String topicStatus;

// Réseau
WiFiClientSecure netClient;
MQTTClient mqttClient(2048); // Buffer 2 Ko

// État appareil
String bootId;
uint32_t reportSeq = 0;
uint32_t discardCount = 0;
String currentScenario = "normal";
bool forceDisconnect = false;
bool skipNextAck = false;
std::vector<String> statusRequests;

// Timers non-bloquants
uint32_t lastSampleMs = 0;
uint32_t lastReconnectAttemptMs = 0;
uint32_t lastRetryMs = 0;
bool firstSampleSent = false;

// ================= QUEUE =================
struct PendingReport {
  String reportId;
  String measuredAt;
  float temperatureC;
  float humidityRh;
  int eco2Ppm;
  int aqi;
  bool valid;
  String source;
  uint32_t lastSendMs;
};

std::vector<PendingReport> pendingQueue;

// ================= OUTILS =================
String getUtcIsoNow() {
  struct tm timeinfo;
  if (!getLocalTime(&timeinfo, 100)) return "";
  char buf[25];
  strftime(buf, sizeof(buf), "%Y-%m-%dT%H:%M:%SZ", &timeinfo);
  return String(buf);
}

String makeReportId() {
  reportSeq++;
  char buf[96];
  snprintf(buf, sizeof(buf), "%s-%s-%06lu", DEVICE_ID, bootId.c_str(), (unsigned long)reportSeq);
  return String(buf);
}

String serializeReport(const PendingReport& r, bool replayed) {
  JsonDocument doc;
  doc["device_id"] = DEVICE_ID;
  doc["report_id"] = r.reportId;
  doc["measured_at"] = r.measuredAt;
  doc["temperature_c"] = r.temperatureC;
  doc["humidity_rh"] = r.humidityRh;
  doc["eco2_ppm"] = r.eco2Ppm;
  doc["aqi"] = r.aqi;
  doc["valid"] = r.valid;
  doc["source"] = r.source;
  doc["replayed"] = replayed;

  String out;
  serializeJson(doc, out);
  return out;
}

void logEvent(const char* event, const String& extra = "") {
  Serial.printf("[%s] [%lums] boot=%s dev=%s scen=%s q=%u disc=%lu %s %s\n",
                getUtcIsoNow().c_str(),
                (unsigned long)millis(),
                bootId.c_str(),
                DEVICE_ID,
                currentScenario.c_str(),
                (unsigned int)pendingQueue.size(),
                (unsigned long)discardCount,
                event,
                extra.c_str());
}

// ================= SCÉNARIOS =================
PendingReport createSampleFromScenario(const String& scen) {
  PendingReport r;
  r.reportId = makeReportId();
  r.measuredAt = getUtcIsoNow();
  r.source = "wokwi";
  r.lastSendMs = 0;

  if (scen == "high") {
    r.temperatureC = 35.0;
    r.humidityRh = 85.0;
    r.eco2Ppm = 1800;
    r.aqi = 5;
    r.valid = true;
  } else if (scen == "invalid") {
    r.temperatureC = 25.0;
    r.humidityRh = 50.0;
    r.eco2Ppm = 600;
    r.aqi = 2;
    r.valid = false;
  } else {
    // normal
    r.temperatureC = 25.0;
    r.humidityRh = 50.0;
    r.eco2Ppm = 600;
    r.aqi = 2;
    r.valid = true;
  }
  return r;
}

void enqueueReport(const PendingReport& r) {
  if (pendingQueue.size() >= MAX_QUEUE_SIZE) {
    String dropped = pendingQueue.front().reportId;
    pendingQueue.erase(pendingQueue.begin());
    discardCount++;
    logEvent("overflow_drop", "dropped=" + dropped);
  }
  pendingQueue.push_back(r);
  logEvent("sampled", "id=" + r.reportId + " ts=" + r.measuredAt);
}

void publishReport(PendingReport& r, bool replayed) {
  if (!mqttClient.connected()) return;
  String payload = serializeReport(r, replayed);
  // A QoS 1 publish can dispatch an incoming ack and erase r before returning.
  const String reportId = r.reportId;
  r.lastSendMs = millis();
  bool ok = mqttClient.publish(topicTelemetry.c_str(), payload.c_str(), false, 1);
  logEvent(replayed ? "retry" : "publish_attempt",
           "id=" + reportId + " ok=" + String(ok ? "1" : "0"));
}

// ================= CALLBACKS MQTT =================
void handleAck(const String& payload) {
  JsonDocument doc;
  if (deserializeJson(doc, payload)) return;

  const char* dev = doc["device_id"] | "";
  const char* repId = doc["report_id"] | "";
  const char* status = doc["status"] | "";
  bool dup = doc["duplicate"] | false;

  if (String(dev) != DEVICE_ID || String(status) != "stored") return;

  for (size_t i = 0; i < pendingQueue.size(); ++i) {
    if (pendingQueue[i].reportId == repId) {
      if (skipNextAck) {
        skipNextAck = false;
        logEvent("test_ack_loss", "id=" + String(repId));
        return;
      }
      pendingQueue.erase(pendingQueue.begin() + i);
      logEvent("stored_ack", "id=" + String(repId) + " dup=" + String(dup ? "true" : "false"));
      return;
    }
  }
  logEvent("ack_ignored", "id=" + String(repId));
}

void handleCommand(const String& payload) {
  JsonDocument doc;
  if (deserializeJson(doc, payload)) return;

  const char* action = doc["action"] | "";
  const char* cmdId = doc["command_id"] | "";
  if (String(action) != "status" || strlen(cmdId) != 36) return;

  // Never publish from the MQTT callback. QoS 1 waits for a PUBACK.
  if (statusRequests.size() < 16) statusRequests.push_back(String(cmdId));
  else logEvent("status_queue_full");
}

void sendNextStatus() {
  if (statusRequests.empty() || !mqttClient.connected()) return;
  String cmdId = statusRequests.front();
  statusRequests.erase(statusRequests.begin());

  JsonDocument reply;
  reply["device_id"] = DEVICE_ID;
  reply["command_id"] = cmdId;
  reply["state"] = "online";
  reply["buffer_size"] = (int)pendingQueue.size();
  reply["discard_count"] = discardCount;
  reply["source"] = "wokwi";

  String out;
  serializeJson(reply, out);
  bool ok = mqttClient.publish(topicStatus.c_str(), out.c_str(), false, 1);
  logEvent(ok ? "status_reply" : "status_failed", "cmd=" + cmdId);
}

void onMqttMessage(String &topic, String &payload) {
  if (topic == topicAck) {
    handleAck(payload);
  } else if (topic == topicCommand) {
    handleCommand(payload);
  }
}

// ================= CONNEXIONS =================
void connectWifiAndNtp() {
  WiFi.mode(WIFI_STA);
  WiFi.setAutoReconnect(true);
  WiFi.begin(WIFI_SSID, WIFI_PASS);
  Serial.print("Connexion Wi-Fi");
  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
    Serial.print(".");
  }
  Serial.println(" OK !");

  configTime(0, 0, "pool.ntp.org", "time.nist.gov");
  Serial.print("Synchro NTP UTC");
  struct tm timeinfo;
  while (!getLocalTime(&timeinfo, 500)) {
    Serial.print(".");
  }
  Serial.println(" OK -> " + getUtcIsoNow());
}

void connectMqtt() {
  if (forceDisconnect || WiFi.status() != WL_CONNECTED) return;
  if (millis() - lastReconnectAttemptMs < RECONNECT_INTERVAL_MS && lastReconnectAttemptMs != 0) return;
  lastReconnectAttemptMs = millis();

  Serial.printf("Connexion MQTT TLS -> %s:%d ...\n", MQTT_HOST, MQTT_PORT);
  if (mqttClient.connect(DEVICE_ID, MQTT_USER, MQTT_PASS)) {
    bool subAck = mqttClient.subscribe(topicAck.c_str(), 1);
    bool subCmd = mqttClient.subscribe(topicCommand.c_str(), 1);
    if (!subAck || !subCmd) mqttClient.disconnect();
    logEvent("reconnect", "sub_ack=" + String(subAck) + " sub_cmd=" + String(subCmd));
  } else {
    logEvent("mqtt_connect_fail", "err=" + String(mqttClient.lastError()));
  }
}

// ================= COMMANDES SÉRIE =================
void handleSerialCommands() {
  if (!Serial.available()) return;
  String cmd = Serial.readStringUntil('\n');
  cmd.trim();
  if (cmd.length() == 0) return;

  if (cmd == "normal" || cmd == "high" || cmd == "invalid") {
    currentScenario = cmd;
    PendingReport r = createSampleFromScenario(currentScenario);
    enqueueReport(r);
    publishReport(pendingQueue.back(), false);
  } else if (cmd == "lose_ack") {
    skipNextAck = true;
  } else if (cmd == "malformed") {
    mqttClient.publish(topicTelemetry.c_str(), "{\"bad\":", false, 1);
    logEvent("test_malformed");
  } else if (cmd == "disconnect") {
    forceDisconnect = true;
    mqttClient.disconnect();
    logEvent("forced_disconnect");
  } else if (cmd == "reconnect") {
    forceDisconnect = false;
    lastReconnectAttemptMs = 0;
    connectMqtt();
  } else if (cmd == "overflow") {
    for (int i = 0; i < 62; ++i) {
      enqueueReport(createSampleFromScenario("normal"));
    }
    logEvent("test_overflow_done");
  } else if (cmd == "reboot") {
    ESP.restart();
  } else {
    Serial.println("Commandes: normal | high | invalid | lose_ack | malformed | disconnect | reconnect | overflow | reboot");
  }
}

// ================= SETUP & LOOP =================
void setup() {
  Serial.begin(115200);
  delay(500);

  // Génère un boot_id unique
  char b[16];
  snprintf(b, sizeof(b), "%08lX", (unsigned long)esp_random());
  bootId = String(b);

  topicTelemetry = String("iaq/v1/") + DEVICE_ID + "/telemetry";
  topicAck       = String("iaq/v1/") + DEVICE_ID + "/ack";
  topicCommand   = String("iaq/v1/") + DEVICE_ID + "/command";
  topicStatus    = String("iaq/v1/") + DEVICE_ID + "/status";

  Serial.println("\n=== IAQ ESP32-C3 Wokwi Firmware ===");
  Serial.println("Boot ID: " + bootId);

  connectWifiAndNtp();

  netClient.setHandshakeTimeout(5);
  netClient.setCACert(CA_CERT_PEM);
  mqttClient.begin(MQTT_HOST, MQTT_PORT, netClient);
  mqttClient.setKeepAlive(30);
  mqttClient.onMessage(onMqttMessage);

  connectMqtt();
  lastSampleMs = millis();
}

void loop() {
  handleSerialCommands();

  if (!forceDisconnect && !mqttClient.connected()) {
    connectMqtt();
  }
  mqttClient.loop();
  sendNextStatus();

  // Mesure toutes les 60 s (ou dès la première connexion)
  if ((!firstSampleSent && mqttClient.connected()) || (millis() - lastSampleMs >= SAMPLE_INTERVAL_MS)) {
    firstSampleSent = true;
    lastSampleMs = millis();
    PendingReport r = createSampleFromScenario(currentScenario);
    enqueueReport(r);
    if (mqttClient.connected()) {
      publishReport(pendingQueue.back(), false);
    }
  }

  // Retry borné (1 rapport en attente toutes les 5 s)
  if (mqttClient.connected() && !pendingQueue.empty() && (millis() - lastRetryMs >= RETRY_INTERVAL_MS)) {
    lastRetryMs = millis();
    if (millis() - pendingQueue.front().lastSendMs >= RETRY_INTERVAL_MS) {
      publishReport(pendingQueue.front(), true);
    }
  }

  delay(10);
}