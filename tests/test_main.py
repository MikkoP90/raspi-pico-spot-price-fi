from types import SimpleNamespace

from formatting import to_segments
from main import App
from prices import parse_time

CONFIG = SimpleNamespace(MARGIN=0.5, TRANSFER_FEE=3.09, ELECTRICITY_TAX=2.917875)
WIFI = SimpleNamespace(WIFI_SSID="net", WIFI_PASSWORD="pw")
NOON = parse_time("2026-01-01T12:00:00Z")


class Board:
    """Fake display, Wi-Fi, clock and web, all in one. Time moves in seconds."""

    def __init__(self):
        self.seconds = 0
        self.router = True
        self.web = True
        self.radio = False
        self.joined = False
        self.connects = 0
        self.requests = 0
        self.shown = None
        self.flash = {}

    def status(self):
        return -1

    # flash
    def load(self):
        return dict(self.flash)

    def save(self, prices):
        self.flash = dict(prices)

    # display
    def refresh(self, segments):
        self.shown = segments

    def blank(self):
        pass

    # wlan
    def active(self, on):
        self.radio = on

    def connect(self, ssid, password):
        self.connects += 1
        self.joined = True

    def disconnect(self):
        self.joined = False

    def isconnected(self):
        return self.radio and self.joined and self.router

    # clock
    def mono(self):
        return self.seconds

    def now(self):
        return NOON + self.seconds

    def sync(self):
        pass

    # web: 5 c/kWh for every quarter from the day's start to the next day's end
    def get(self, url, timeout):
        if not self.web:
            raise OSError("unreachable")
        self.requests += 1
        first = self.now() // 86400 * 86400
        entries = [
            {"startDate": iso(start), "price": 5.0}
            for start in range(first, first + 2 * 86400, 900)
        ]
        return SimpleNamespace(
            status_code=200, json=lambda: {"prices": entries}, close=lambda: None
        )


def iso(seconds):
    from datetime import UTC, datetime

    return datetime.fromtimestamp(seconds, UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def make(board):
    return App(CONFIG, WIFI, board, board, board.get, board, lambda: None, board)


def run(app, board, seconds, step=1):
    for _ in range(0, seconds, step):
        app.step()
        board.seconds += step


def test_fetches_once_a_day_with_wifi_off_in_between():
    board = Board()
    app = make(board)
    run(app, board, 5)
    assert board.shown == to_segments("11.51")
    assert not board.radio

    run(app, board, 3 * 86400, step=60)
    assert board.requests == 4  # at start, then at 13:00 on three days
    assert board.connects == 4
    assert board.shown == to_segments("11.51")
    assert not board.radio


def test_no_wifi_at_start():
    board = Board()
    board.router = False
    app = make(board)
    run(app, board, 20)
    assert board.shown == to_segments("----")
    run(app, board, 20)
    assert board.shown == to_segments("Err ")
    assert not board.radio

    board.router = True
    run(app, board, 120)
    assert board.shown == to_segments("11.51")


def test_keeps_showing_prices_through_a_day_without_web():
    board = Board()
    app = make(board)
    run(app, board, 5)
    board.web = False
    run(app, board, 86400, step=60)  # until noon the next day
    assert board.shown == to_segments("11.51")

    run(app, board, 86400, step=60)  # the list has run out
    assert board.shown == to_segments("Err ")


def test_no_fetch_without_the_time():
    board = Board()

    def sync():
        raise OSError("no NTP")

    board.sync = sync
    app = make(board)
    run(app, board, 5)
    assert board.requests == 0
    assert board.shown == to_segments("Err ")
    assert not board.radio


def test_unexpected_error_does_not_stop_the_loop():
    board = Board()

    def connect(ssid, password):
        board.connects += 1
        raise RuntimeError("radio")

    board.connect = connect
    app = make(board)
    run(app, board, 25)
    assert board.shown == to_segments("Err ")
    assert board.connects == 1  # it waits before trying again
    assert not board.radio


def test_stored_prices_are_used_after_a_power_cut_when_the_apis_are_down():
    board = Board()
    run(make(board), board, 5)

    board.web = False
    board.shown = None
    app = make(board)  # a restart: only the flash is left
    run(app, board, 5)
    assert board.shown == to_segments("11.51")


def test_stored_prices_are_not_used_before_the_clock_is_set():
    board = Board()
    run(make(board), board, 5)

    board.router = False
    app = make(board)
    run(app, board, 40)
    assert board.shown == to_segments("Err ")
