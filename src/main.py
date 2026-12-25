"""Start-up and main loop. Runs on power-on when copied to the Pico W."""

import log
from formatting import ERROR, STARTING, format_price, to_segments
from prices import fetch_prices, to_epoch
from schedule import PriceSchedule
from store import Store
from tariff import total_price

CONNECT_TIMEOUT = 30


class App:
    def __init__(self, config, wifi, display, wlan, get, clock, feed, store):
        """clock has mono(), now() and sync(). See BoardClock."""
        self.config = config
        self.wifi = wifi
        self.display = display
        self.wlan = wlan
        self.get = get
        self.clock = clock
        self.feed = feed
        self.store = store
        self.schedule = PriceSchedule()
        self.schedule.prices = store.load()  # usable once the clock is set
        self.synced = False
        self.connect_started = None  # None while Wi-Fi is off
        self.tried = False

    def step(self):
        """One round of the main loop. An unexpected error does not stop it."""
        self.feed()
        try:
            self._round()
        except Exception as error:
            log.write("unexpected error", error)
            # Drop the prices and wait before fetching again.
            self.schedule.prices = {}
            self._give_up()
            self.display.refresh(to_segments(ERROR))

    def _round(self):
        mono = self.clock.mono()
        if self.connect_started is None:
            if self.schedule.due(mono):
                self._connect(mono)
        elif self.wlan.isconnected():
            self._update(mono)
        elif mono - self.connect_started >= CONNECT_TIMEOUT:
            log.write(f"Wi-Fi connection failed, status {self.wlan.status()}")
            self._give_up()
        self.display.refresh(to_segments(self._text()))

    def _connect(self, mono):
        self.connect_started = mono  # first, in case connect fails
        self.wlan.active(True)
        self.wlan.connect(self.wifi.WIFI_SSID, self.wifi.WIFI_PASSWORD)

    def _disconnect(self):
        self.connect_started = None
        try:
            self.wlan.disconnect()
            self.wlan.active(False)
        except Exception as error:
            log.write(f"could not switch Wi-Fi off: {error}")

    def _give_up(self):
        self._disconnect()
        self.schedule.failed(self.clock.mono())
        self.tried = True

    def _update(self, mono):
        """Set the clock, fetch the prices and switch Wi-Fi off again."""
        self.display.blank()  # requests block, so no digit may stay lit
        self.feed()
        try:
            self.clock.sync()
            self.synced = True
        except Exception as error:
            log.write(f"clock sync failed: {error}")
        # Without the time there is no telling which price is current.
        prices = fetch_prices(self.get, self.feed) if self.synced else None
        if prices is None:
            self._give_up()
            return
        self.tried = True
        self.schedule.succeeded(prices, self.clock.mono(), self.clock.now())
        self._disconnect()
        if not self.schedule.failures:
            self.store.save(self.schedule.prices)
        log.write(f"got {len(prices)} prices")

    def _text(self):
        spot = self.schedule.current(self.clock.now() if self.synced else None)
        if spot is None:
            return ERROR if self.tried else STARTING
        return format_price(
            total_price(
                spot,
                self.config.MARGIN,
                self.config.TRANSFER_FEE,
                self.config.ELECTRICITY_TAX,
            )
        )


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

    def now(self):
        return to_epoch(*self.time.gmtime()[:6])

    def utc(self):
        return "{:04}-{:02}-{:02} {:02}:{:02}:{:02}Z".format(*self.time.gmtime()[:6])

    def sync(self):
        import ntptime

        ntptime.settime()


def main():
    import network
    import requests
    import wifi_access
    from machine import WDT, WDT_RESET, reset_cause

    import config
    from display import Display

    clock = BoardClock()
    log.path = "log.txt"
    log.stamp = lambda: f"+{clock.mono()}s"  # seconds since start-up
    # machine.reset() also counts as a watchdog reset on this chip.
    cause = "the watchdog or a software reset" if reset_cause() == WDT_RESET else "power-on"
    log.write(f"started by {cause}")

    try:
        wlan = network.WLAN(network.STA_IF)
        # 8388 ms is the longest the RP2040 watchdog allows.
        feed = WDT(timeout=8388).feed if getattr(config, "WATCHDOG", True) else lambda: None
        app = App(
            config, wifi_access, Display(), wlan, requests.get, clock, feed, Store()
        )
        # The time of day is only known after the clock has been set.
        log.stamp = lambda: clock.utc() if app.synced else f"+{clock.mono()}s"
        while True:
            app.step()
    except Exception as error:
        log.write("stopped", error)
        raise


if __name__ == "__main__":
    main()
