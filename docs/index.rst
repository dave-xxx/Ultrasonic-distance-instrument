Ultrasonic Distance Instrument
==============================

MicroPython-based parking distance assistant running on the **Raspberry Pi Pico W**.
The system measures obstacle distance with an **HC-SR04** ultrasonic sensor,
compensates the speed of sound using environmental data from a **BME280** sensor,
renders a reversing-camera style interface on an **SH1106** OLED display,
provides distance-dependent acoustic alerts through a passive **HW-508** piezo buzzer,
and toggles between centimeters and inches via a debounced push button.

.. toctree::
   :maxdepth: 2
   :caption: Contents

   api

Project Overview
----------------

The firmware runs a single non-blocking main loop in ``main.py`` coordinated
with object-oriented component drivers located in ``drivers/``:

* **HC-SR04 ultrasonic sensor** (``drivers/hcsr04.py``) – measures raw and
  temperature/humidity-compensated distance every 100 ms.
* **Parking OLED display** (``drivers/update_display.py``) – draws reversing guide
  lines, three progressive proximity segments, the centered numeric value, and the
  active unit icon, skipping I2C redraws when the screen state has not changed.
* **Passive piezo buzzer** (``drivers/buzzer.py``) – non-blocking PWM tone and
  beeping cadence controlled by obstacle proximity.
* **Push button** (``drivers/button.py``) – polling-based debounced input
  switching between ``cm`` and ``inch``.
* **Main application** (``main.py``) – integrates all modules with a median
  distance filter (``DistanceFilter``) and graceful fallbacks on sensor errors.

Indices and tables
------------------

* :ref:`genindex`
* :ref:`modindex`
