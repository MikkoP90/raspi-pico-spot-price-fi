from types import SimpleNamespace

from formatting import to_segments
from main import App

CONFIG = SimpleNamespace(MARGIN=0.5, TRANSFER_FEE=3.09, ELECTRICITY_TAX=2.917875)
WIFI = SimpleNamespace(WIFI_SSID="net", WIFI_PASSWORD="pw")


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
    app = App(CONFIG, WIFI, board, board, board.get, board, lambda: None)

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


def test_unexpected_error_shows_err_and_the_loop_carries_on():
    board = Board()
    board.connected = True
    app = App(CONFIG, WIFI, board, board, board.get, board, lambda: None)
    fetches = []

    def broken_utc():
        fetches.append(board.now)
        raise RuntimeError("broken")

    working_utc, board.utc = board.utc, broken_utc
    run(app, board, 50)
    assert board.shown == to_segments("Err ")
    assert len(fetches) == 1  # it waits before trying again

    board.utc = working_utc
    run(app, board, 30)
    assert board.shown == to_segments("11.51")


def test_failing_wifi_connect_is_not_retried_at_once():
    board = Board()

    def connect(ssid, password):
        board.connects += 1
        raise OSError("radio")

    board.connect = connect
    app = App(CONFIG, WIFI, board, board, board.get, board, lambda: None)
    run(app, board, 25)
    assert board.connects == 1
