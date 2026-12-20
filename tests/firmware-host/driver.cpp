#include <ArduinoJson.h>
#include <cassert>
#include <ctime>
#include <iostream>
#include <random>
#include <string>

// Host adapters. Serial commands and MQTT packets travel over stdin/stdout.
// millis is controlled by the test. Measurement UTC comes from the host.
struct String : std::string {
  using std::string::string;
  String(const std::string& s) : std::string(s) {}
  explicit String(int n) : std::string(std::to_string(n)) {}
  size_t write(uint8_t c) { push_back(c); return 1; }
  size_t write(const uint8_t* p, size_t n) { append((const char*)p, n); return n; }
  void trim() {}
};
uint32_t ticks = 0;
uint32_t millis() { return ticks; }
void delay(int) {}
unsigned esp_random() { return std::random_device{}(); }
bool getLocalTime(tm *t, int) {
  auto now = time(nullptr);
  *t = *gmtime(&now);
  return true;
}
void configTime(int, int, const char*, const char*) {}
struct {
  String input;
  void begin(int) {}
  bool available() { return !input.empty(); }
  String readStringUntil(char) { String s; s.swap(input); return s; }
  void print(String) {}
  void println(String) {}
  template<class... T> void printf(const char* fmt, T... args) {
    std::printf(fmt, args...);
  }
} Serial;
struct { void restart() { std::exit(0); } } ESP;
constexpr int WIFI_STA = 1, WL_CONNECTED = 1;
struct {
  void mode(int) {}
  void setAutoReconnect(bool) {}
  void begin(const char*, const char*) {}
  int status() { return WL_CONNECTED; }
} WiFi;
struct WiFiClientSecure {
  void setCACert(const char*) {}
  void setHandshakeTimeout(int) {}
};
struct MQTTClient {
  bool online = false, inCallback = false;
  String ackDuringPublish;
  void (*callback)(String&, String&);
  MQTTClient(int) {}
  void begin(const char*, int, WiFiClientSecure&) {}
  void setKeepAlive(int) {}
  void onMessage(void (*fn)(String&, String&)) { callback = fn; }
  bool connect(const char*, const char*, const char*) { return online = true; }
  void disconnect() { online = false; }
  bool connected() { return online; }
  bool subscribe(const char*, int qos) { return qos == 1; }
  int lastError() { return 0; }
  void loop() {}
  bool publish(const char* topic, const char* payload, bool retain, int qos) {
    assert(!inCallback && !retain && qos == 1 && online);
    std::cout << "TX " << topic << " " << payload << "\n";
    if (!ackDuringPublish.empty()) {
      String ackTopic = "iaq/v1/room-01/ack";
      inCallback = true;
      callback(ackTopic, ackDuringPublish);
      inCallback = false;
      ackDuringPublish.clear();
    }
    return true;
  }
};

#include "../../firmware/src/main.cpp"

int main(int argc, char** argv) {
  setup();
  if (argc == 2 && String(argv[1]) == "--callback-test") {
    // Removing the front shifts the second report into the same memory.
    enqueueReport(createSampleFromScenario("normal"));
    enqueueReport(createSampleFromScenario("high"));
    ticks = 5000;
    mqttClient.ackDuringPublish =
        R"({"device_id":"room-01","status":"stored","report_id":")" +
        pendingQueue.front().reportId + "\"}";
    publishReport(pendingQueue.front(), true);
    assert(pendingQueue.size() == 1);
    assert(pendingQueue.front().lastSendMs == 0);
    return 0;
  }
  std::string line;
  while (std::getline(std::cin, line)) {
    if (line[0] == '+') ticks += std::stoul(line.substr(1));
    else if (line[0] == '@') {
      auto pos = line.find(' ');
      String topic(line.substr(1, pos - 1)), payload(line.substr(pos + 1));
      mqttClient.inCallback = true;
      mqttClient.callback(topic, payload);
      mqttClient.inCallback = false;
    } else Serial.input = line;
    loop();
    std::cout << "DONE " << pendingQueue.size() << " " << discardCount << std::endl;
  }
}
