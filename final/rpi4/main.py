import threading
import paho.mqtt.client as mqtt
from flask import Flask, render_template_string
from flask_socketio import SocketIO
from sense_hat import SenseHat

# ── Config ──────────────────────────────────────────────────────────────────
BROKER = "localhost"
TOPICS = ["goal/left", "goal/right"]

# ── State ────────────────────────────────────────────────────────────────────
score = {"left": 0, "right": 0}
sense = SenseHat()
sense.clear()

app = Flask(__name__)
socketio = SocketIO(app, cors_allowed_origins="*")

# ── Sense HAT helpers ────────────────────────────────────────────────────────
RED = (220, 30, 30)
BLUE = (30, 100, 220)
OFF = (0, 0, 0)
WHITE = (200, 200, 200)


def show_goal_flash(side):
    color = RED if side == "left" else BLUE
    for _ in range(3):
        sense.clear(*color)
        __import__("time").sleep(0.3)
        sense.clear()
        __import__("time").sleep(0.2)
    show_score()


def show_score():
    sense.show_message(
        f"{score['left']}-{score['right']}",
        text_colour=WHITE,
        back_colour=OFF,
        scroll_speed=0.06
    )

# ── MQTT callbacks ────────────────────────────────────────────────────────────


def on_connect(client, userdata, flags, rc):
    print(f"[MQTT] Connected (rc={rc})")
    for topic in TOPICS:
        client.subscribe(topic)
        print(f"[MQTT] Subscribed to {topic}")


def on_message(client, userdata, msg):
    topic = msg.topic          # "goal/left" or "goal/right"
    side = topic.split("/")[1]

    if side not in score:
        return

    score[side] += 1
    print(
        f"[GOAL] {side.upper()} scores! Score: {score['left']}-{score['right']}")

    # Push score update to all browser clients
    socketio.emit("score_update", score)

    # Drive Sense HAT in a background thread so MQTT isn't blocked
    threading.Thread(target=show_goal_flash, args=(side,), daemon=True).start()


def mqtt_thread():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(BROKER, 1883, 60)
    client.loop_forever()


# ── Flask routes ──────────────────────────────────────────────────────────────
HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Goal Line Technology</title>
  <script src="https://cdn.socket.io/4.7.2/socket.io.min.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: system-ui, sans-serif;
      background: #0a0e1a;
      color: #f0f0f0;
      min-height: 100vh;
      display: flex;
      flex-direction: column;
      align-items: center;
      justify-content: center;
      gap: 24px;
    }
    h1 { font-size: 1.1rem; letter-spacing: 0.15em; color: #888; text-transform: uppercase; }
    .scoreboard {
      display: flex;
      align-items: center;
      gap: 40px;
    }
    .team {
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 8px;
    }
    .team-name {
      font-size: 0.85rem;
      letter-spacing: 0.1em;
      color: #aaa;
      text-transform: uppercase;
    }
    .score-val {
      font-size: 7rem;
      font-weight: 700;
      line-height: 1;
      transition: transform 0.15s ease, color 0.3s ease;
    }
    .score-val.flash { transform: scale(1.2); color: #fff; }
    #left-score  { color: #e84040; }
    #right-score { color: #4080e8; }
    .sep { font-size: 5rem; color: #444; font-weight: 300; }
    .status {
      font-size: 0.8rem;
      color: #555;
      letter-spacing: 0.05em;
    }
    #goal-banner {
      position: fixed;
      top: 0; left: 0; right: 0;
      padding: 18px;
      text-align: center;
      font-size: 2rem;
      font-weight: 700;
      letter-spacing: 0.2em;
      text-transform: uppercase;
      opacity: 0;
      transition: opacity 0.2s;
      pointer-events: none;
    }
    #goal-banner.show { opacity: 1; }
    #goal-banner.left  { background: rgba(220,40,40,0.9); }
    #goal-banner.right { background: rgba(40,100,220,0.9); }
  </style>
</head>
<body>
  <div id="goal-banner"></div>
  <h1>Goal Line Technology</h1>
  <div class="scoreboard">
    <div class="team">
      <div class="team-name">Home</div>
      <div class="score-val" id="left-score">0</div>
    </div>
    <div class="sep">—</div>
    <div class="team">
      <div class="team-name">Away</div>
      <div class="score-val" id="right-score">0</div>
    </div>
  </div>
  <div class="status" id="status">Waiting for connection…</div>

  <script>
    const socket = io();
    const leftEl   = document.getElementById("left-score");
    const rightEl  = document.getElementById("right-score");
    const statusEl = document.getElementById("status");
    const banner   = document.getElementById("goal-banner");

    socket.on("connect",    () => statusEl.textContent = "Connected · Live");
    socket.on("disconnect", () => statusEl.textContent = "Disconnected");

    function flash(el, side) {
      banner.textContent = "GOAL!";
      banner.className = "show " + side;
      el.classList.add("flash");
      setTimeout(() => {
        el.classList.remove("flash");
        banner.className = "";
      }, 1200);
    }

    socket.on("score_update", data => {
      const prevLeft  = parseInt(leftEl.textContent);
      const prevRight = parseInt(rightEl.textContent);
      leftEl.textContent  = data.left;
      rightEl.textContent = data.right;
      if (data.left  > prevLeft)  flash(leftEl,  "left");
      if (data.right > prevRight) flash(rightEl, "right");
    });
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML)


# ── Entry point ───────────────────────────────────────────────────────────────
if __name__ == "__main__":
    t = threading.Thread(target=mqtt_thread, daemon=True)
    t.start()
    print("[Flask] Starting on http://0.0.0.0:5000")
    socketio.run(app, host="0.0.0.0", port=5000)
