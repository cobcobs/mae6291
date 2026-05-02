import RPi.GPIO as GPIO
from mfrc522 import SimpleMFRC522
import time
import smtplib
from email.message import EmailMessage
import ssl
from time import asctime

# ---------------- GPIO SETUP ----------------
GPIO.setmode(GPIO.BOARD)

REED_PIN = 11
LOCK_PIN = 16

GPIO.setup(REED_PIN, GPIO.IN, pull_up_down=GPIO.PUD_DOWN)
GPIO.setup(LOCK_PIN, GPIO.OUT)

reader = SimpleMFRC522()

# ---------------- EMAIL SETUP ----------------
email_sender = "###"
email_password = "###"
email_receiver = ["###"]

context = ssl.create_default_context()

def send_email():
    now = str(asctime())

    msg = EmailMessage()
    msg['From'] = email_sender
    msg['To'] = email_receiver
    msg['Subject'] = "Magnetic Lock Unlocked"

    header = "Jacob sent you a message on " + now + "\n"
    text = """To whom it may concern,

If you are seeing this message, you are getting an automated message from my Raspberry Pi.

A maglock has been unlocked.

Best,
Jacob
"""
    msg.set_content(header + text)

    with smtplib.SMTP_SSL('smtp.gmail.com', 465, context=context) as smtp:
        smtp.login(email_sender, email_password)
        smtp.send_message(msg)

# ---------------- RFID TAGS ----------------
TAG_1 = 814239512312
TAG_2 = 112233445566
TAG_3 = 998877665544

SEQUENCE = [TAG_3, TAG_1, TAG_2]
sequence_index = 0

WAIT_FOR_REED = 0
RFID_SEQUENCE = 1
state = WAIT_FOR_REED

def reset_sequence():
    global sequence_index
    sequence_index = 0
    print("RFID sequence reset")

# ---------------- MAIN LOOP ----------------
try:
    while True:
        reed = GPIO.input(REED_PIN)

        # -------- STATE 1: WAIT FOR REED --------
        if state == WAIT_FOR_REED:
            GPIO.output(LOCK_PIN, GPIO.LOW)

            if reed:
                print("Reed active → start RFID checking")
                reset_sequence()
                state = RFID_SEQUENCE

        # -------- STATE 2: RFID SEQUENCE --------
        elif state == RFID_SEQUENCE:
            # If reed drops, abort immediately
            if not reed:
                print("Reed lost → abort RFID mode")
                reset_sequence()
                state = WAIT_FOR_REED
                continue

            print("Waiting for RFID tag...")
            tag_id, text = reader.read()  # blocking

            # Check reed again after scan
            reed = GPIO.input(REED_PIN)
            if not reed:
                print("Reed lost during scan → abort")
                reset_sequence()
                state = WAIT_FOR_REED
                continue

            print("Scanned:", tag_id)

            if tag_id == SEQUENCE[sequence_index]:
                print(f"Correct tag {sequence_index+1}")
                sequence_index += 1

                if sequence_index == len(SEQUENCE):
                    print("SEQUENCE COMPLETE → UNLOCK")
                    GPIO.output(LOCK_PIN, GPIO.HIGH)
                    send_email()
                    time.sleep(1)
                    GPIO.output(LOCK_PIN, GPIO.LOW)

                    reset_sequence()
                    state = WAIT_FOR_REED
            else:
                print("Wrong tag → reset sequence")
                reset_sequence()

        time.sleep(0.1)

except KeyboardInterrupt:
    GPIO.cleanup()