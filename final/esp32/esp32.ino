#include <PubSubClient.h>
#include <WiFi.h>

// ── Config — edit these
// ───────────────────────────────────────────────────────
const char* WIFI_SSID = "GWdevice";
const char* WIFI_PASSWORD = "###";
const char* MQTT_BROKER = "###";  // RPi 4 IP
const char* MQTT_TOPIC = "goal/left";
const int IR_RECEIVE_PIN = 2; // D0
const int IR_EMIT_PIN = 21; // D7
const int DEBOUNCE_MS = 10000;

// ── Globals
// ───────────────────────────────────────────────────────────────────
WiFiClient wifiClient;
PubSubClient mqtt(wifiClient);
unsigned long lastGoalMs = 0;

// ── WiFi
// ──────────────────────────────────────────────────────────────────────
void connectWifi() {
  Serial.print("Connecting to WiFi");
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }
  Serial.println("\nWiFi connected: " + WiFi.localIP().toString());
}

// ── MQTT
// ──────────────────────────────────────────────────────────────────────
void connectMqtt() {
  mqtt.setServer(MQTT_BROKER, 1883);
  while (!mqtt.connected()) {
    Serial.print("Connecting to MQTT...");
    if (mqtt.connect("esp32-left-goal")) {
      Serial.println("connected");
    } else {
      Serial.print("failed, rc=");
      Serial.println(mqtt.state());
      delay(2000);
    }
  }
}

// ── Setup
// ─────────────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  pinMode(IR_EMIT_PIN, INPUT);
  digitalWrite(IR_EMIT_PIN, HIGH);  // emitter always on
  pinMode(IR_RECEIVE_PIN, INPUT);
  connectWifi();
  connectMqtt();
  Serial.println("Watching IR beam on GPIO " + String(IR_RECEIVE_PIN));
}

// ── Loop
// ──────────────────────────────────────────────────────────────────────
void loop() {
  // Keep MQTT alive
  if (!mqtt.connected()) connectMqtt();
  mqtt.loop();

  // Beam broken = LOW
  if (digitalRead(IR_RECEIVE_PIN) == LOW) {
    unsigned long now = millis();
    if (now - lastGoalMs > DEBOUNCE_MS) {
      lastGoalMs = now;
      Serial.println("GOAL! Publishing to " + String(MQTT_TOPIC));
      mqtt.publish(MQTT_TOPIC, "1");
    }
  }

  delay(20);
}
