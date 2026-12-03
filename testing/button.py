"""
Author: Dominik Pitrun
Description: Debounced push button read by polling (no interrupt).

The button connects the GPIO to 3V3, the internal pull-down keeps it at 0
when released. A press is reported once, only after the input has been
stable at 1 for ``debounce_ms``. Contact bounce on press and on release
therefore never produces an extra press.

Example
-------
.. code-block:: python

    from button import Button
    import time

    button = Button(pin=19)
    while True:
        if button.was_pressed():
            print("Pressed")
        time.sleep_ms(5)
"""

from machine import Pin
import time


class Button:
    """Push button to 3V3 with internal pull-down, debounced by polling."""

    def __init__(self, pin=19, debounce_ms=30):
        """
        :param pin: GPIO connected to the button (other side to 3V3).
        :param debounce_ms: How long the input must be stable to count.
        """
        self._pin = Pin(pin, Pin.IN, Pin.PULL_DOWN)
        self._debounce_ms = debounce_ms
        self._raw = self._pin.value()
        self._stable = self._raw
        self._changed_ms = time.ticks_ms()

    def was_pressed(self, now=None):
        """
        Call it every few ms from the main loop.

        :param now: Current ``time.ticks_ms()``; read here when omitted.
        :return: True once for every press (stable change 0 -> 1).
        """
        if now is None:
            now = time.ticks_ms()
        raw = self._pin.value()

        if raw != self._raw:
            # Input changed: restart the stability timer
            self._raw = raw
            self._changed_ms = now
            return False

        if raw != self._stable and time.ticks_diff(now, self._changed_ms) >= self._debounce_ms:
            self._stable = raw
            return raw == 1

        return False

    def is_pressed(self):
        """Debounced state: True while the button is held."""
        return self._stable == 1


def demo():
    """Print every press; press Ctrl+C to stop."""
    button = Button(pin=19)
    count = 0
    print("Press the button; press Ctrl+C to stop")
    try:
        while True:
            if button.was_pressed():
                count += 1
                print("Pressed {}x".format(count))
            time.sleep_ms(5)
    except KeyboardInterrupt:
        print("\nProgram stopped.")


if __name__ == "__main__":
    demo()
