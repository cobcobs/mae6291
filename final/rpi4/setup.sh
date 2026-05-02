sudo apt update && sudo apt install -y mosquitto mosquitto-clients python3-pip
sudo pip3 install flask flask-socketio paho-mqtt sense-hat

# Allow anonymous MQTT connections on local network
echo -e "listener 1883\nallow_anonymous true" | sudo tee /etc/mosquitto/conf.d/local.conf
sudo systemctl enable mosquitto
sudo systemctl restart mosquitto
