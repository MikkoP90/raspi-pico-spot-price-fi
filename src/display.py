"""Driver for the Waveshare Pico-8SEG-LED (4 multiplexed digits)."""

import time

from machine import SPI, Pin

_MOSI = 11
_SCK = 10
_RCLK = 9
_DIGITS = (0xFE, 0xFD, 0xFB, 0xF7)  # leftmost first
_NONE = 0xFF


class Display:
    def __init__(self):
        self.rclk = Pin(_RCLK, Pin.OUT)
        self.rclk(1)
        self.spi = SPI(
            1, 10_000_000, polarity=0, phase=0, sck=Pin(_SCK), mosi=Pin(_MOSI), miso=None
        )
        self.blank()  # the registers hold random data at power-on

    def _write(self, digit, segments):
        self.spi.write(bytes((digit, segments)))
        self.rclk(0)
        self.rclk(1)

    def refresh(self, segments):
        """Light each digit once. Takes about 8 ms, so call it continuously."""
        for digit, value in zip(_DIGITS, segments):
            self._write(digit, value)
            time.sleep_ms(2)
        self.blank()

    def blank(self):
        self._write(_NONE, 0)
