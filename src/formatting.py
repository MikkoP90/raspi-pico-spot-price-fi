"""Turn prices into what the 4-digit display shows.

No hardware imports, so it runs on a computer too. Only string methods that
MicroPython has are used (it has no str.rjust).
"""

STARTING = "----"
ERROR = "Err "

_DOT = 0x80
_SEGMENTS = {
    " ": 0x00,
    "-": 0x40,
    "0": 0x3F,
    "1": 0x06,
    "2": 0x5B,
    "3": 0x4F,
    "4": 0x66,
    "5": 0x6D,
    "6": 0x7D,
    "7": 0x07,
    "8": 0x7F,
    "9": 0x6F,
    "E": 0x79,
    "r": 0x50,
}


def format_price(price):
    """Return the text for a price, using as many decimals as fit (at most 2).

    The text fills exactly 4 digits. A "." does not take a digit of its own.
    Returns ERROR if the price does not fit at all.
    """
    for decimals in (2, 1, 0):
        text = f"{price:.{decimals}f}"
        if text.startswith("-") and not text.strip("-0."):
            text = text[1:]  # no "-0.00"
        digits = len(text) - text.count(".")
        if digits <= 4:
            return " " * (4 - digits) + text
    return ERROR


def to_segments(text):
    """Return the 4 segment bytes for a display text, leftmost digit first."""
    segments = []
    for char in text:
        if char == ".":
            segments[-1] |= _DOT
        else:
            segments.append(_SEGMENTS[char])
    return segments
