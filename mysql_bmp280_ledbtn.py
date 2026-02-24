from bmp280 import BMP280
from smbus2 import SMBus
import time
from datetime import datetime
import pymysql
import RPi.GPIO as GPIO

# ========================
# GPIO SETUP
# ========================
GPIO.setmode(GPIO.BCM)

LED_HIGH = 17
LED_LOW = 27
BTN_ONOFF = 4
BTN_UP = 5
BTN_DOWN = 6

GPIO.setup(LED_HIGH, GPIO.OUT)
GPIO.setup(LED_LOW, GPIO.OUT)
#GPIO.setup(LED_NORMAL, GPIO.OUT)

GPIO.setup(BTN_ONOFF, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(BTN_UP, GPIO.IN, pull_up_down=GPIO.PUD_UP)
GPIO.setup(BTN_DOWN, GPIO.IN, pull_up_down=GPIO.PUD_UP)

# ========================
# SENSOR INIT
# ========================
bus = SMBus(1)
bmp = BMP280(i2c_dev=bus, i2c_addr=0x76)

# ========================
# DB CONNECTION
# ========================
db = pymysql.connect(
    host="localhost",
    user="mmastore",
    password="psw",
    database="EmbeddedLab",
    autocommit=False
)

# ========================
# SYSTEM VARIABLES
# ========================
system_on = True
HIGH_TEMP = 24
LOW_TEMP = 23

# ========================
# CREATE TABLE
# ========================
with db.cursor() as cur:
    cur.execute("""
        CREATE TABLE IF NOT EXISTS Sensor (
          id INT AUTO_INCREMENT PRIMARY KEY,
          timestamp DATETIME NOT NULL,
          temperature FLOAT NOT NULL,
          pressure FLOAT NULL
        )
    """)
    db.commit()

print("System started...")

try:
    while True:

        # ========================
        # BUTTON HANDLING
        # ========================
        if GPIO.input(BTN_ONOFF) == 0:
            system_on = not system_on
            print("System ON" if system_on else "System OFF")
            time.sleep(0.3)  # debounce

        if GPIO.input(BTN_UP) == 0:
            HIGH_TEMP += 1
            print(f"New HIGH threshold: {HIGH_TEMP}")
            time.sleep(0.3)

        if GPIO.input(BTN_DOWN) == 0:
            LOW_TEMP -= 1
            print(f"New LOW threshold: {LOW_TEMP}")
            time.sleep(0.3)

        if system_on:
            # ========================
            # SENSOR READ
            # ========================
            temp = bmp.get_temperature()
            pres = bmp.get_pressure()
            ts = datetime.now()

            # ========================
            # DB INSERT
            # ========================
            with db.cursor() as cur:
                cur.execute(
                    "INSERT INTO Sensor (timestamp, temperature, pressure) VALUES (%s, %s, %s)",
                    (ts, float(temp), float(pres))
                )
            db.commit()

            print(f"{ts} Temp={temp:.2f}C  Pressure={pres:.2f} hPa")

            # ========================
            # LED CONTROL
            # ========================
            if temp > HIGH_TEMP:
                GPIO.output(LED_HIGH, GPIO.LOW)
                GPIO.output(LED_LOW, GPIO.HIGH)
            elif temp < LOW_TEMP:
                GPIO.output(LED_LOW, GPIO.LOW)
                GPIO.output(LED_HIGH, GPIO.HIGH)
            else :
                GPIO.output(LED_HIGH, GPIO.HIGH)
                GPIO.output(LED_LOW, GPIO.HIGH)

        else:
            GPIO.output(LED_HIGH, GPIO.HIGH)
            GPIO.output(LED_LOW, GPIO.HIGH)
            #GPIO.output(LED_NORMAL, GPIO.LOW)

        time.sleep(2)

except KeyboardInterrupt:
    print("Stopped")

finally:
    GPIO.cleanup()
    db.close()

