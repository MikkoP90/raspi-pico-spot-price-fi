"""Start-up and main loop. Runs on power-on when copied to the Pico W."""

from formatting import ERROR, STARTING, format_price, to_segments
from prices import fetch_price
from schedule import PriceSchedule
from tariff import total_price

WIFI_RETRY = 30
CLOCK_RETRY = 60
CLOCK_RESYNC = 86400


class App:
    def __init__(self, config, wifi, display, wlan, get, clock, feed):
        """clock has mono(), wall(), utc() and sync(). See BoardClock."""
        self.config = config
        self.wifi = wifi
        self.display = display
        self.wlan = wlan
        self.get = get
        self.clock = clock
        self.feed = feed
        self.schedule = PriceSchedule()
        self.synced = False
        self.next_connect = 0
        self.next_sync = 0
        self.tried = False

    def step(self):
        """One round of the main loop. An unexpected error does not stop it."""
        self.feed()
        try:
            self._round()
        except Exception as error:
            print("unexpected error:", error)
            # Drop the price and wait before fetching again.
            self.schedule.price = None
            self.schedule.failed(self.clock.mono())
            self.tried = True
            self.display.refresh(to_segments(ERROR))

    def _round(self):
        mono = self.clock.mono()
        if not self.wlan.isconnected():
            self._connect(mono)
        elif mono >= self.next_sync:
            self._sync(mono)
        elif self.schedule.due(mono):
            self._fetch()
        self.display.refresh(to_segments(self._text(self.clock.mono())))

    def _connect(self, mono):
        if mono >= self.next_connect:
            self.next_connect = mono + WIFI_RETRY  # first, in case connect fails
            self.wlan.connect(self.wifi.WIFI_SSID, self.wifi.WIFI_PASSWORD)

    def _sync(self, mono):
        self.display.blank()
        try:
            self.clock.sync()
            self.synced = True
            self.next_sync = mono + CLOCK_RESYNC
        except Exception as error:
            print("clock sync failed:", error)
            self.next_sync = mono + CLOCK_RETRY

    def _fetch(self):
        self.display.blank()  # a request blocks, so no digit may stay lit
        now = self.clock.utc() if self.synced else None
        spot = fetch_price(self.get, now, self.feed)
        mono = self.clock.mono()
        self.tried = True
        if spot is None:
            self.schedule.failed(mono)
            return
        total = total_price(
            spot,
            self.config.MARGIN,
            self.config.TRANSFER_FEE,
            self.config.ELECTRICITY_TAX,
        )
        print("spot", spot, "total", total)
        self.schedule.succeeded(total, mono, self.clock.wall() if self.synced else None)

    def _text(self, mono):
        price = self.schedule.current(mono)
        if price is not None:
            return format_price(price)
        return ERROR if self.tried else STARTING


class BoardClock:
    def __init__(self):
        import time

        self.time = time
        self.ticks = time.ticks_ms()
        self.ms = 0

    def mono(self):
        # ticks_ms wraps around after some days, so add up the differences.
        ticks = self.time.ticks_ms()
        self.ms += self.time.ticks_diff(ticks, self.ticks)
        self.ticks = ticks
        return self.ms // 1000

    def wall(self):
        return int(self.time.time())

    def utc(self):
        return "{:04}-{:02}-{:02}T{:02}:{:02}:{:02}.000Z".format(*self.time.gmtime()[:6])

    def sync(self):
        import ntptime

        ntptime.settime()


def main():
    import network
    import requests
    import wifi_access
    from machine import WDT

    import config
    from display import Display

    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    # 8388 ms is the longest the RP2040 watchdog allows.
    feed = WDT(timeout=8388).feed if getattr(config, "WATCHDOG", True) else lambda: None
    app = App(config, wifi_access, Display(), wlan, requests.get, BoardClock(), feed)
    while True:
        app.step()


if __name__ == "__main__":
    main()
