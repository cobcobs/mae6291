# main.py  —  Pi Pico 2 W receiver / alert
# Subscribes to goal/left and goal/right, blinks LED on goal

import time
import network
import machine
from umqtt.simple import MQTTClient

# ── Config ────────────────────────────────────────────────────────────────────
WIFI_SSID = "GWdevice"
WIFI_PASSWORD = "###"
MQTT_BROKER = "###"   # RPi 4 IP address
CLIENT_ID = b"pico-receiver"
TOPICS = [b"goal/left", b"goal/right"]
LED_PIN = 15

# ── Setup ─────────────────────────────────────────────────────────────────────
led = machine.Pin(LED_PIN, machine.Pin.OUT)


def connect_wifi():
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    if not wlan.isconnected():
        wlan.connect(WIFI_SSID, WIFI_PASSWORD)
        while not wlan.isconnected():
            time.sleep(0.5)
    print("WiFi connected:", wlan.ifconfig())


def blink_goal():
    for _ in range(5):
        led.on()
        time.sleep(0.15)
        led.off()
        time.sleep(0.1)

# ── MQTT callback ─────────────────────────────────────────────────────────────


def on_message(topic, msg):
    print(f"Goal on {topic}! Blinking LED.")
    blink_goal()


def connect_mqtt():
    client = MQTTClient(CLIENT_ID, MQTT_BROKER, port=1883)
    client.set_callback(on_message)
    client.connect()
    for topic in TOPICS:
        client.subscribe(topic)
        print("Subscribed to", topic)
    return client

# ── Main loop ─────────────────────────────────────────────────────────────────


def main():
    connect_wifi()
    client = connect_mqtt()
    print("Waiting for goals...")
    while True:
        try:
            client.check_msg()   # non-blocking check
        except Exception as e:
            print("MQTT error, reconnecting:", e)
            time.sleep(2)
            try:
                client = connect_mqtt()
            except:
                pass
        time.sleep_ms(50)


main()
