"""The driver against a model of the board's two chained 74HC595 registers.

The first byte sent ends up in the digit select register (a low bit selects a
digit), the second in the segment register. A rising edge on RCLK copies both to
the outputs. This wiring follows Waveshare's schematic (docs/display.md); not checked on a board.
"""

import importlib
import sys
import types

import pytest

from formatting import ERROR, STARTING, format_price, to_segments


class Registers:
    def __init__(self):
        self.shift = 0xFE7F  # left over from before: the first digit fully lit
        self.outputs = self.shift
        self.level = 0
        self.ms = 0
        self.changes = []  # (ms, outputs)

    def write(self, data):
        for byte in data:
            self.shift = ((self.shift << 8) | byte) & 0xFFFF

    def rclk(self, level):
        if level and not self.level:
            self.outputs = self.shift
            self.changes.append((self.ms, self.outputs))
        self.level = level

    def sleep_ms(self, ms):
        self.ms += ms

    def lit(self):
        """Return the segments each digit is showing right now."""
        select, segments = self.outputs >> 8, self.outputs & 0xFF
        return [segments if not select >> digit & 1 else 0 for digit in range(4)]

    def lit_time(self):
        """Return {(digit, segments): ms} for everything that has been lit."""
        times = {}
        for (start, outputs), (end, _) in zip(self.changes, self.changes[1:]):
            select, segments = outputs >> 8, outputs & 0xFF
            for digit in range(4):
                if not select >> digit & 1 and segments and end > start:
                    key = (digit, segments)
                    times[key] = times.get(key, 0) + end - start
        return times


@pytest.fixture
def board(monkeypatch):
    registers = Registers()

    class Pin:
        OUT = 1

        def __init__(self, *args):
            pass

        def __call__(self, level):
            registers.rclk(level)

    class SPI:
        def __init__(self, *args, **kwargs):
            pass

        def write(self, data):
            registers.write(data)

    monkeypatch.setitem(sys.modules, "machine", types.SimpleNamespace(Pin=Pin, SPI=SPI))
    monkeypatch.delitem(sys.modules, "display", raising=False)
    module = importlib.import_module("display")
    monkeypatch.setattr(module, "time", registers)
    yield types.SimpleNamespace(registers=registers, Display=module.Display)
    sys.modules.pop("display", None)


def test_starts_dark(board):
    board.Display()
    assert board.registers.lit() == [0, 0, 0, 0]


@pytest.mark.parametrize(
    "text",
    [format_price(p) for p in (8.89, 12.34, -1.23, -12.3, 123.4, -100, 1000)] + [STARTING, ERROR],
)
def test_each_digit_gets_its_own_segments_for_the_same_time(board, text):
    display = board.Display()
    segments = to_segments(text)
    display.refresh(segments)
    expected = {(digit, value): 2 for digit, value in enumerate(segments) if value}
    assert board.registers.lit_time() == expected


def test_no_digit_stays_lit_after_a_frame(board):
    display = board.Display()
    display.refresh(to_segments("8.8.8.8."))
    assert board.registers.lit() == [0, 0, 0, 0]
