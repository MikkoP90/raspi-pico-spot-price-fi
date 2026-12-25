from types import SimpleNamespace

from formatting import to_segments
from main import App

CONFIG = SimpleNamespace(
    WIFI_SSID="net", WIFI_PASSWORD="pw", MARGIN=0.5, TRANSFER_FEE=3.09, ELECTRICITY_TAX=2.917875
)


class Board:
    """Fake display, Wi-Fi, clock and web, all in one."""

    def __init__(self):
        self.now = 0
        self.connected = False
        self.online = True
        self.connects = 0
        self.shown = None

    # display
    def refresh(self, segments):
        self.shown = segments

    def blank(self):
        pass

    # wlan
    def isconnected(self):
        return self.connected

    def connect(self, ssid, password):
        self.connects += 1

    # clock
    def mono(self):
        return self.now

    def wall(self):
        return self.now

    def utc(self):
        return "2026-01-01T10:00:00.000Z"

    def sync(self):
        pass

    def get(self, url, timeout):
        if not self.online:
            raise OSError("unreachable")
        return SimpleNamespace(
            status_code=200, json=lambda: {"PriceWithTax": 0.05}, close=lambda: None
        )


def run(app, board, seconds):
    for _ in range(seconds):
        app.step()
        board.now += 1


def test_from_power_on_through_an_outage_and_back():
    board = Board()
    app = App(CONFIG, board, board, board.get, board, lambda: None)

    run(app, board, 65)
    assert board.shown == to_segments("----")
    assert board.connects == 3  # at 0, 30 and 60 s

    board.connected = True
    run(app, board, 5)
    assert board.shown == to_segments("11.51")

    board.online = False
    run(app, board, 900)
    assert board.shown == to_segments("Err ")

    board.online = True
    run(app, board, 400)
    assert board.shown == to_segments("11.51")
