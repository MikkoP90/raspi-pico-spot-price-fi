"""Clients for the two price APIs. All prices returned are c/kWh with VAT.

The HTTP function is passed in (requests.get on the board), so this module runs
on a computer too.
"""

SPOT_HINTA_URL = "https://api.spot-hinta.fi/JustNow"
PORSSISAHKO_URL = "https://api.porssisahko.net/v2/latest-prices.json"
TIMEOUT_S = 5
# Spot prices outside this range (c/kWh) are taken to be bad data.
MIN_PRICE = -100
MAX_PRICE = 600


def _check(price):
    """Return the price as a float, or raise ValueError if it is not believable."""
    price = float(price)
    if not MIN_PRICE <= price <= MAX_PRICE:  # also rejects "nan" and "inf"
        raise ValueError(f"impossible price {price}")
    return price


def parse_spot_hinta(data):
    """PriceWithTax is in EUR/kWh."""
    return _check(float(data["PriceWithTax"]) * 100)


def parse_porssisahko(data, now):
    """Return the price for the time now, or None if the list does not have it.

    now is a UTC string like "2026-01-31T22:45:00.000Z". The API's timestamps
    have the same form, so they can be compared as strings.
    """
    for entry in data["prices"]:
        if entry["startDate"] <= now < entry["endDate"]:
            return _check(entry["price"])
    return None


def _get_json(get, url):
    response = get(url, timeout=TIMEOUT_S)
    try:
        if response.status_code != 200:
            raise OSError(f"HTTP status {response.status_code}")
        return response.json()
    finally:
        response.close()


def fetch_price(get, now, feed=lambda: None):
    """Try spot-hinta.fi, then porssisahko.net. Return None if both fail.

    now is None when the clock is not set, which rules out porssisahko.net.
    feed is called before each request, to feed the watchdog.
    """
    feed()
    try:
        return parse_spot_hinta(_get_json(get, SPOT_HINTA_URL))
    except Exception as error:  # any failure means: try the other source
        print("spot-hinta.fi failed:", error)
    if now is None:
        return None
    feed()
    try:
        return parse_porssisahko(_get_json(get, PORSSISAHKO_URL), now)
    except Exception as error:
        print("porssisahko.net failed:", error)
    return None
