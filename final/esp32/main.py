# main.py  —  ESP32-C3 sensor node (left goal)
# Publishes to MQTT topic "goal/left" when IR beam is broken

import time
import network
import machine
from umqtt.simple import MQTTClient

# ── Config ────────────────────────────────────────────────────────────────────
WIFI_SSID = "GWdevice"
WIFI_PASSWORD = "###"
MQTT_BROKER = "###"   # RPi 4 IP address
MQTT_TOPIC = b"goal/left"
CLIENT_ID = b"esp32-left-goal"
IR_PIN = 4                # GPIO connected to IR receiver output
DEBOUNCE_MS = 2000             # ms to ignore further triggers after a goal

# ── WiFi connection ───────────────────────────────────────────────────────────


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        print(f"Connecting to {WIFI_SSID}...")
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        while not wlan.isconnected():
            time.sleep(0.5)
    print("WiFi connected:", wlan.ifconfig())

# ── MQTT connection ───────────────────────────────────────────────────────────


def connect_mqtt():
    client = MQTTClient(CLIENT_ID, MQTT_BROKER, port=1883)
    client.connect()
    print("MQTT connected to", MQTT_BROKER)
    return client

# ── Main loop ─────────────────────────────────────────────────────────────────


def main():
    connect_wifi()
    client = connect_mqtt()

    ir = machine.Pin(IR_PIN, machine.Pin.IN)
    last_goal_ms = 0

    print("Watching IR beam on GPIO", IR_PIN)

    while True:
        # Beam broken = LOW (ball crossed line)
        if ir.value() == 0:
            now = time.ticks_ms()
            if time.ticks_diff(now, last_goal_ms) > DEBOUNCE_MS:
                last_goal_ms = now
                print("GOAL detected! Publishing...")
                try:
                    client.publish(MQTT_TOPIC, b"1")
                except Exception as e:
                    print("Publish error:", e)
                    # Attempt reconnect
                    try:
                        client = connect_mqtt()
                    except:
                        pass
        time.sleep_ms(20)


main()
