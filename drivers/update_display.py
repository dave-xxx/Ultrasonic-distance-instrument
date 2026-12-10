"""
Author: Vojtěch Smerekovský
Description: ParkingDisplay class drawing a reversing-camera style parking
             screen on the SH1106 OLED: guide lines, three proximity
             thirds, the distance value and the unit icon.
"""

from machine import I2C, Pin
from sh1106 import SH1106_I2C
from array import array
import time


class ParkingDisplay:
    def __init__(self):
        """Initializes display attributes and static graphic assets."""
        self.i2c = None
        self.oled = None
        self.is_initialized = False
        self._last_state = None      # what is on the screen now

        # Trapezoid corners (bottom-left, bottom-right, top-right, top-left)
        self._bot_third = array('h', [4, 61, 123, 61, 115, 44, 12, 44])
        self._mid_third = array('h', [15, 39, 112, 39, 105, 24, 22, 24])
        self._top_third = array('h', [25, 19, 102, 19, 95, 4, 32, 4])

        # Pixel-art unit icons
        self._icon_cm = [
            [0,1,1,1,0,0,1,0,0,0,1],
            [1,0,0,0,1,0,1,1,0,1,1],
            [1,0,0,0,0,0,1,0,1,0,1],
            [1,0,0,0,1,0,1,0,0,0,1],
            [0,1,1,1,0,0,1,0,0,0,1]
        ]
        self._icon_inch = [
            [1,1,1,0,1,0,0,0,1,0,0,1,1,1,0,0,1,0,0,0,1],
            [0,1,0,0,1,1,0,0,1,0,1,0,0,0,1,0,1,0,0,0,1],
            [0,1,0,0,1,0,1,0,1,0,1,0,0,0,0,0,1,1,1,1,1],
            [0,1,0,0,1,0,0,1,1,0,1,0,0,0,1,0,1,0,0,0,1],
            [1,1,1,0,1,0,0,0,1,0,0,1,1,1,0,0,1,0,0,0,1]
        ]


    def display_init(self, i2c_id: int = 0, sda: int = 4, scl: int = 5, freq: int = 400_000):
        """
        Initializes the SH1106 OLED display over I2C.

        Args:
            i2c_id (int): Hardware I2C bus ID (0 or 1).
            sda (int): GPIO pin connected to SDA.
            scl (int): GPIO pin connected to SCL.
            freq (int): I2C clock frequency in Hz. 400 kHz refreshes the
                        screen about 4x faster than 100 kHz.
        """
        self.i2c = I2C(i2c_id, sda=Pin(sda), scl=Pin(scl), freq=freq)
        self.oled = SH1106_I2C(self.i2c)
        self.oled.fill(0)
        self.oled.show()

        self.is_initialized = True
        self._last_state = None
        print(f"Display initialized on I2C{i2c_id} (SDA: {sda}, SCL: {scl})")


    def _draw_frame(self):
        """Draws the static parking guide lines and segment gaps."""
        # Slanted side lines
        self.oled.line(2, 61, 31, 2, 1)
        self.oled.line(125, 61, 96, 2, 1)

        # Gaps between the thirds
        self.oled.fill_rect(0, 20, 128, 2, 0)
        self.oled.fill_rect(0, 40, 128, 2, 0)

        # Short horizontal marks
        self.oled.hline(32, 2, 10, 1)   # top
        self.oled.hline(86, 2, 10, 1)
        self.oled.hline(22, 22, 10, 1)  # middle
        self.oled.hline(96, 22, 10, 1)
        self.oled.hline(12, 42, 10, 1)  # bottom
        self.oled.hline(106, 42, 10, 1)


    def _draw_unit(self, unit_idx: int):
        """Draws the CM or INCH icon in the top-left corner."""
        icon = self._icon_cm if unit_idx == 0 else self._icon_inch
        pos_x, pos_y = 2, 2
        for y, row in enumerate(icon):
            for x, value in enumerate(row):
                self.oled.pixel(pos_x + x, pos_y + y, value)


    def update_display(self, distance: float | None, unit_idx: int = 0, LOW=10, MID=40, HIGH=70) -> bool:
        """
        Updates the OLED screen with the current distance, active segments, and unit.
        The screen is redrawn only when something visible changed, because one
        refresh blocks the program for the whole I2C transfer.

        Args:
            distance (float | None): Distance in centimeters, or None if out of range.
            unit_idx (int): 0 for CM, 1 for INCH.

        Returns:
            bool: True if the screen was redrawn.
        """
        if not self.is_initialized:
            raise RuntimeError("Display has not been initialized. Call display_init() first.")

        if distance is None:
            segments = 0
            text = "---"
            text_color = 1
        else:
            # Number of filled thirds according to the distance in cm
            if distance <= LOW:
                segments = 3
            elif distance <= MID:
                segments = 2
            elif distance <= HIGH:
                segments = 1
            else:
                segments = 0

            # Value in the selected unit; text is inverted on the filled middle third
            value = distance if unit_idx == 0 else distance / 2.54
            text = f"{value:.1f}"
            text_color = 0 if segments >= 2 else 1

        state = (segments, text, text_color, unit_idx)
        if state == self._last_state:
            return False
        self._last_state = state

        self.oled.fill(0)
        self._draw_frame()

        if segments >= 1:
            self.oled.poly(0, 0, self._bot_third, 1, True)
        if segments >= 2:
            self.oled.poly(0, 0, self._mid_third, 1, True)
        if segments >= 3:
            self.oled.poly(0, 0, self._top_third, 1, True)

        # Center the text horizontally (128 px wide, 8 px per character)
        text_x = (128 - len(text) * 8) // 2
        self.oled.text(text, text_x, 28, text_color)

        self._draw_unit(unit_idx)
        self.oled.show()
        return True

    def clear(self):
        """Clears the OLED display."""
        if not self.is_initialized:
            raise RuntimeError("Display has not been initialized. Call display_init() first.")

        self.oled.fill(0)
        self.oled.show()
        self._last_state = None


# Example when the file is run on its own
if __name__ == "__main__":
    display = ParkingDisplay()
    display.display_init(i2c_id=0, sda=4, scl=5)

    try:
        display.update_display(distance=60, unit_idx=1)
        while True:
            time.sleep(2)
    except KeyboardInterrupt:
        display.clear()

