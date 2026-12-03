"""
Author: Dominik Pitrun
Description: Ultrasonic distance instrument - main program.

    Initialization -> while True -> Read BME280 -> Measure distance
    -> button pressed? (switch unit) -> Draw display -> Change the beep rate

Timing plan (one loop, no long sleep() anywhere):

=====================  ===========  ==============================================
Activity               Interval     How it runs
=====================  ===========  ==============================================
Button                 every ~5 ms  polled and debounced (30 ms stable), the unit
                                    is switched in the next measurement cycle
Read BME280            2 s          temperature changes slowly; one read blocks
                                    about 16 ms, so it is not read every cycle
Measure HC-SR04        100 ms       HC-SR04 needs at least 60 ms between pings;
                                    median of the last 3 readings is used
Draw display           100 ms       after each measurement, only if the screen
                                    content changed (one refresh ~25 ms)
Buzzer on/off          every ~5 ms  buzzer.update() is non-blocking
=====================  ===========  ==============================================

Invalid data:
- 3 measurements in a row without echo (or over 400 cm) -> distance = None
  -> display shows "---", buzzer is silent; a single missed echo is ignored
- BME280 missing or I2C error -> default 20 degC, 1013 hPa, 50 %
- OLED missing or I2C error -> program keeps measuring and beeping

Files needed on the Pico (root or /lib):
    main.py and from drivers/: hcsr04.py, bme280.py, sh1106.py,
    update_display.py, buzzer.py, button.py
"""

from machine import Pin, I2C
import time

from hcsr04 import HCSR04Measure
from bme280 import BME280
from update_display import ParkingDisplay
from buzzer import ParkingBuzzer
from button import Button


# ---- Pins (see README, Pin connections) ----
PIN_SDA = 4         # I2C0 SDA - OLED + BME280
PIN_SCL = 5         # I2C0 SCL
PIN_TRIG = 20       # HC-SR04 Trig
PIN_ECHO = 21       # HC-SR04 Echo (through 1k/2k divider)
PIN_BUZZER = 22     # HW-508 S (PWM)
PIN_BUTTON = 19     # button to 3V3, internal pull-down
I2C_FREQ = 400_000

# ---- Timing ----
MEASURE_PERIOD_MS = 100
ENV_PERIOD_MS = 2000
LOOP_SLEEP_MS = 5
PRINT_PERIOD_MS = 500

# ---- Measurement ----
MAX_RANGE_CM = 400                    # HC-SR04 range is 2-400 cm
DEFAULT_ENV = (20.0, 1013.25, 50.0)   # temperature degC, pressure hPa, humidity %
FILTER_SIZE = 3                       # median of the last 3 valid readings
MAX_MISSES = 3                        # misses in a row before showing "---"
LOW = 10
MID = 40
HIGH = 70
# ---- Units: index = unit_idx ----
UNITS = ("cm", "in")
CM_PER_UNIT = (1.0, 2.54)

DEBUG = True                          # print the values to the REPL


class DistanceFilter:
    """
    Median of the last valid readings. One missed echo keeps the previous
    value; None is reported only after ``max_misses`` misses in a row.
    """

    def __init__(self, size=FILTER_SIZE, max_misses=MAX_MISSES):
        self._size = size
        self._max_misses = max_misses
        self._values = []
        self._misses = 0

    def add(self, distance):
        """
        :param distance: New reading in cm, or None (no echo).
        :return: Filtered distance in cm, or None.
        """
        if distance is None:
            self._misses += 1
            if self._misses >= self._max_misses:
                self._values = []
        else:
            self._misses = 0
            self._values.append(distance)
            if len(self._values) > self._size:
                self._values.pop(0)

        if not self._values:
            return None
        return sorted(self._values)[len(self._values) // 2]


def read_environment(bme):
    """
    Read the BME280.

    :return: (temperature degC, pressure hPa, humidity %); defaults when the
             sensor is missing or does not answer.
    """
    if bme is None:
        return DEFAULT_ENV
    try:
        temperature = bme.temperature()   # first: starts a new measurement
        humidity = bme.humidity()
        pressure = bme.pressure()
        return (temperature, pressure, humidity)
    except OSError:
        return DEFAULT_ENV


def measure_distance(sensor, env):
    """
    Measure the distance compensated for temperature and humidity.

    :return: Distance in cm, or None (no echo / out of range).
    """
    temperature, pressure, humidity = env
    distance = sensor.get_acc_distance(temperature, pressure, humidity)
    if distance is None or distance > MAX_RANGE_CM:
        return None
    return distance


def format_distance(distance_cm, unit_idx):
    """Return the distance as text in the selected unit, e.g. '25.9 cm'."""
    if distance_cm is None:
        return "---"
    value = distance_cm / CM_PER_UNIT[unit_idx]
    return "{:.1f} {}".format(value, UNITS[unit_idx])


def init_display():
    """Start the parking display; None when the OLED does not answer."""
    display = ParkingDisplay()
    try:
        display.display_init(i2c_id=0, sda=PIN_SDA, scl=PIN_SCL, freq=I2C_FREQ)
        return display
    except OSError:
        print("OLED not found - continuing without display")
        return None


def init_bme(i2c):
    """Start the BME280; None when it does not answer."""
    try:
        return BME280(i2c=i2c)
    except OSError:
        print("BME280 not found - using default 20 degC")
        return None


def main():
    # ---- Initialization: I2C, sensors, unit_idx = 0 ----
    display = init_display()
    if display is not None:
        i2c = display.i2c                 # OLED and BME280 share I2C0
    else:
        i2c = I2C(0, sda=Pin(PIN_SDA), scl=Pin(PIN_SCL), freq=I2C_FREQ)
    bme = init_bme(i2c)

    sensor = HCSR04Measure()
    sensor.sensor_init(trig=PIN_TRIG, echo=PIN_ECHO)

    buzzer = ParkingBuzzer(pin=PIN_BUZZER)
    button = Button(pin=PIN_BUTTON)
    dist_filter = DistanceFilter()

    unit_idx = 0
    button_flag = False
    raw = None
    distance = None
    env = read_environment(bme)

    now = time.ticks_ms()
    next_measure = now
    next_env = time.ticks_add(now, ENV_PERIOD_MS)
    next_print = now

    print("Running; press Ctrl+C to stop")

    try:
        # ---- while True ----
        while True:
            now = time.ticks_ms()

            # ---- Button (polled every loop) ----
            if button.was_pressed(now):
                button_flag = True

            if time.ticks_diff(now, next_measure) >= 0:
                next_measure = time.ticks_add(now, MEASURE_PERIOD_MS)

                # ---- Read BME280 (every ENV_PERIOD_MS) ----
                if time.ticks_diff(now, next_env) >= 0:
                    next_env = time.ticks_add(now, ENV_PERIOD_MS)
                    env = read_environment(bme)

                # ---- Measure distance HC-SR04 + median filter ----
                raw = measure_distance(sensor, env)
                distance = dist_filter.add(raw)

                # ---- Button pressed? -> Switch unit ----
                if button_flag:
                    button_flag = False
                    unit_idx = (unit_idx + 1) % len(UNITS)

                # ---- Draw display (only redraws when something changed) ----
                if display is not None:
                    try:
                        display.update_display(distance, unit_idx, LOW=10, MID=40, HIGH=70)
                    except OSError:
                        print("OLED I2C error - continuing without display")
                        display = None

                # ---- Change the beep rate ----
                buzzer.set_frequency(distance)

            if DEBUG and time.ticks_diff(now, next_print) >= 0:
                next_print = time.ticks_add(now, PRINT_PERIOD_MS)
                print("{:>9} | raw {:>9} | {:.1f} degC".format(
                    format_distance(distance, unit_idx),
                    format_distance(raw, unit_idx), env[0]))

            # Runs every ~5 ms, so beeps keep their length
            buzzer.update(time.ticks_ms())
            time.sleep_ms(LOOP_SLEEP_MS)

    except KeyboardInterrupt:
        print("\nProgram stopped. Exiting...")

    finally:
        buzzer.deinit()
        if display is not None:
            display.clear()


# Run this only when executed directly, not when imported
if __name__ == "__main__":
    main()

