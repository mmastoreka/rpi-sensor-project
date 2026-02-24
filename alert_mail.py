import time
import smtplib
from email.message import EmailMessage
from datetime import datetime, timedelta

from bmp280 import BMP280
from smbus2 import SMBus


THRESHOLD_C = 25
CHECK_EVERY_SEC = 10
COOLDOWN_MIN = 30  #send the email 1 in 30 minutes
SENSOR_ADDR = 0x76

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587

FROM_EMAIL = "frommail@gmail.com"
TO_EMAIL = "tomail@gmail.com"
APP_PASSWORD = "gmailapppsw"  # Gmail App Password

# ==================

bus = SMBus(1)
bmp = BMP280(i2c_dev=bus, i2c_addr=SENSOR_ADDR)

last_sent = datetime.min

def send_email(temp_c: float, pres_hpa: float):
    msg = EmailMessage()
    msg["Subject"] = f"[RPi ALERT] Temperature {temp_c:.2f}°C > {THRESHOLD_C:.1f}°C"
    msg["From"] = FROM_EMAIL
    msg["To"] = TO_EMAIL
    msg.set_content(
        f"Alert from Raspberry Pi\n\n"
        f"Time: {datetime.now().isoformat(sep=' ', timespec='seconds')}\n"
        f"Temperature: {temp_c:.2f} °C\n"
        f"Pressure: {pres_hpa:.2f} hPa\n"
        f"Threshold: {THRESHOLD_C:.1f} °C\n"
    )

    with smtplib.SMTP(SMTP_HOST, SMTP_PORT) as s:
        s.ehlo()
        s.starttls()
        s.login(FROM_EMAIL, APP_PASSWORD)
        s.send_message(msg)

while True:
    temp = float(bmp.get_temperature())
    pres = float(bmp.get_pressure())

    now = datetime.now()
    if temp >= THRESHOLD_C and (now - last_sent) >= timedelta(minutes=COOLDOWN_MIN):
        try:
            send_email(temp, pres)
            last_sent = now
            print(f"Email sent at {now} (T={temp:.2f}°C)")
        except Exception as e:
            print("Email failed:", e)

    time.sleep(CHECK_EVERY_SEC)

