Component API Reference
=======================

This page documents the public interfaces of the custom component classes
implemented in ``drivers/`` as well as the filtering and coordination helpers
in ``main.py``.

Ultrasonic Sensor (``hcsr04``)
------------------------------

.. py:module:: hcsr04

.. autoclass:: HCSR04Measure
   :members:
   :undoc-members:

Parking Display (``update_display``)
------------------------------------

.. py:module:: update_display

.. autoclass:: ParkingDisplay
   :members:
   :undoc-members:

Parking Buzzer (``buzzer``)
---------------------------

.. py:module:: buzzer

Non-blocking PWM controller for the passive piezo buzzer module (HW-508):

* ``distance_cm`` is ``None`` or greater than ``far_cm`` -- silent
* ``distance_cm`` is less than ``near_cm`` -- continuous tone
* in between -- short beeps with pause ``pause_ms_per_cm * distance_cm``

.. autoclass:: ParkingBuzzer
   :members:
   :undoc-members:

Push Button (``button``)
------------------------

.. py:module:: button

Polling-based debounced button connected between GPIO and 3V3 with an internal
pull-down resistor. Reports a single press event only after the input stays high
for at least ``debounce_ms``.

.. autoclass:: Button
   :members:
   :undoc-members:

Main Application (``main``)
---------------------------

.. py:module:: main

.. autoclass:: DistanceFilter
   :members:
   :undoc-members:

.. autofunction:: read_environment

.. autofunction:: measure_distance

.. autofunction:: format_distance

.. autofunction:: init_display

.. autofunction:: init_bme
