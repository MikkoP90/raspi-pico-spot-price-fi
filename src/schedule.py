"""When to fetch, and which price is current. No hardware imports.

mono is a count of seconds that only goes up. now is the UTC time in seconds
since 1970, or None when the clock is not set.
"""

QUARTER = 900
DAY = 86400
# Tomorrow's prices are normally out by this time of day (UTC).
FETCH_AT = 13 * 3600
NOT_PUBLISHED_RETRY = 3600
MIN_INTERVAL = 60
MAX_RETRY = 3600


class PriceSchedule:
    def __init__(self):
        self.prices = {}
        self.next_fetch = 0
        self.failures = 0

    def due(self, mono):
        return mono >= self.next_fetch

    def succeeded(self, prices, mono, now):
        self.prices.update(prices)
        for start in list(self.prices):
            if start + QUARTER <= now:
                del self.prices[start]
        if self.current(now) is None:
            self.failed(mono)  # the list does not cover this moment
            return
        self.failures = 0
        time_of_day = now % DAY
        has_tomorrow = max(self.prices) // DAY > now // DAY
        if time_of_day >= FETCH_AT and not has_tomorrow:
            wait = NOT_PUBLISHED_RETRY
        else:
            wait = (FETCH_AT - time_of_day) % DAY or DAY
        self.next_fetch = mono + max(wait, MIN_INTERVAL)

    def failed(self, mono):
        self.failures += 1
        delay = MIN_INTERVAL * 2 ** min(self.failures - 1, 6)
        self.next_fetch = mono + min(delay, MAX_RETRY)

    def current(self, now):
        """Return the spot price for the time now, or None."""
        if now is None:
            return None
        return self.prices.get(now - now % QUARTER)
