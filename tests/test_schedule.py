from schedule import DAY, PriceSchedule

MIDNIGHT = 20000 * DAY


def quarters(first, last):
    return {t: 1.0 for t in range(MIDNIGHT + first, MIDNIGHT + last, 900)}


def test_fetches_at_start():
    assert PriceSchedule().due(0)
    assert PriceSchedule().current(MIDNIGHT) is None


def test_fetches_again_at_13_utc():
    schedule = PriceSchedule()
    schedule.succeeded(quarters(0, DAY), mono=0, now=MIDNIGHT + 9 * 3600)
    assert schedule.next_fetch == 4 * 3600


def test_once_a_day_when_tomorrow_is_included():
    schedule = PriceSchedule()
    schedule.succeeded(quarters(0, 2 * DAY), mono=0, now=MIDNIGHT + 13 * 3600)
    assert schedule.next_fetch == DAY


def test_tries_hourly_until_tomorrow_is_published():
    schedule = PriceSchedule()
    schedule.succeeded(quarters(0, DAY), mono=0, now=MIDNIGHT + 14 * 3600)
    assert schedule.next_fetch == 3600


def test_current_price_and_old_prices_are_dropped():
    schedule = PriceSchedule()
    prices = {MIDNIGHT: 1.0, MIDNIGHT + 900: 2.0, MIDNIGHT + 1800: 3.0}
    schedule.succeeded(prices, mono=0, now=MIDNIGHT + 1000)
    assert MIDNIGHT not in schedule.prices
    assert schedule.current(MIDNIGHT + 1799) == 2.0
    assert schedule.current(MIDNIGHT + 1800) == 3.0
    assert schedule.current(MIDNIGHT + 2700) is None


def test_list_without_the_current_time_counts_as_a_failure():
    schedule = PriceSchedule()
    schedule.succeeded(quarters(0, 900), mono=0, now=MIDNIGHT + DAY)
    assert schedule.failures == 1
    assert schedule.next_fetch == 60


def test_retries_back_off_to_an_hour():
    schedule = PriceSchedule()
    delays = []
    for _ in range(9):
        schedule.failed(1000)
        delays.append(schedule.next_fetch - 1000)
    assert delays == [60, 120, 240, 480, 960, 1920, 3600, 3600, 3600]
