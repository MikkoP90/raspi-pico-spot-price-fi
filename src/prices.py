"""Clients for the two price APIs.

A price list is a dict: quarter-hour start (seconds since 1970, UTC) -> price in
c/kWh with VAT. The HTTP function is passed in (requests.get on the board), so
this module runs on a computer too.
"""

import log

PORSSISAHKO_URL = "https://api.porssisahko.net/v2/latest-prices.json"
SPOT_HINTA_URL = "https://api.spot-hinta.fi/TodayAndDayForward"
TIMEOUT_S = 5
# Spot prices outside this range (c/kWh) are taken to be bad data.
MIN_PRICE = -100
MAX_PRICE = 600


def to_epoch(year, month, day, hour, minute, second):
    """Seconds since 1970 for a UTC time. Same result on every board."""
    year -= month <= 2
    era_year = year % 400
    day_of_year = (153 * ((month + 9) % 12) + 2) // 5 + day - 1
    day_of_era = era_year * 365 + era_year // 4 - era_year // 100 + day_of_year
    days = year // 400 * 146097 + day_of_era - 719468
    return days * 86400 + hour * 3600 + minute * 60 + second


def parse_time(text):
    """Read "2026-01-31T22:45:00.000Z" or "2026-02-01T00:45:00+02:00"."""
    seconds = to_epoch(
        int(text[0:4]),
        int(text[5:7]),
        int(text[8:10]),
        int(text[11:13]),
        int(text[14:16]),
        int(text[17:19]),
    )
    if text[-6] in "+-":
        offset = int(text[-5:-3]) * 3600 + int(text[-2:]) * 60
        seconds -= offset if text[-6] == "+" else -offset
    return seconds


def _price_list(entries):
    """Build a price list from (timestamp, price) pairs, skipping bad prices."""
    prices = {}
    for start, price in entries:
        price = float(price)
        if MIN_PRICE <= price <= MAX_PRICE:  # also rejects "nan" and "inf"
            prices[parse_time(start)] = price
    if not prices:
        raise ValueError("no usable prices")
    return prices


def parse_porssisahko(data):
    """price is in c/kWh."""
    return _price_list((e["startDate"], e["price"]) for e in data["prices"])


def parse_spot_hinta(data):
    """PriceWithTax is in EUR/kWh."""
    return _price_list((e["DateTime"], float(e["PriceWithTax"]) * 100) for e in data)


def _get_json(get, url):
    response = get(url, timeout=TIMEOUT_S)
    try:
        if response.status_code != 200:
            raise OSError(f"HTTP status {response.status_code}")
        return response.json()
    finally:
        response.close()


def fetch_prices(get, feed=lambda: None):
    """Try porssisahko.net, then spot-hinta.fi. Return None if both fail.

    feed is called before each request, to feed the watchdog.
    """
    for url, parse in (
        (PORSSISAHKO_URL, parse_porssisahko),
        (SPOT_HINTA_URL, parse_spot_hinta),
    ):
        feed()
        try:
            return parse(_get_json(get, url))
        except Exception as error:  # any failure means: try the other source
            log.write(f"{url} failed: {error}")
    return None
