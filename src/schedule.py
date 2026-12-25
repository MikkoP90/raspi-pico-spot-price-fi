"""When to fetch, and how long a price stays valid. No hardware imports.

mono is a count of seconds that only goes up. wall is the clock time in seconds,
or None when the clock is not set.
"""

QUARTER = 900
FETCH_DELAY = 10  # fetch this long after a quarter hour starts
GRACE = 30  # keep the old price this long while the new one is fetched
UNSYNCED_INTERVAL = 300
MIN_INTERVAL = 60
MAX_RETRY = 300


class PriceSchedule:
    def __init__(self):
        self.price = None
        self.expires = 0
        self.next_fetch = 0
        self.failures = 0

    def due(self, mono):
        return mono >= self.next_fetch

    def succeeded(self, price, mono, wall):
        self.price = price
        self.failures = 0
        if wall is None:
            self.expires = mono + QUARTER
            self.next_fetch = mono + UNSYNCED_INTERVAL
        else:
            left = QUARTER - wall % QUARTER
            self.expires = mono + left + GRACE
            self.next_fetch = mono + max(left + FETCH_DELAY, MIN_INTERVAL)

    def failed(self, mono):
        self.failures += 1
        delay = MIN_INTERVAL * 2 ** min(self.failures - 1, 3)
        self.next_fetch = mono + min(delay, MAX_RETRY)

    def current(self, mono):
        """Return the price if it is still valid, otherwise None."""
        if self.price is not None and mono < self.expires:
            return self.price
        return None
