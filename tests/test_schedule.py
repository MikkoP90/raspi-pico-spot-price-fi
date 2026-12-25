from schedule import PriceSchedule


def test_fetches_at_start():
    assert PriceSchedule().due(0)
    assert PriceSchedule().current(0) is None


def test_with_clock_follows_the_quarter_hour():
    schedule = PriceSchedule()
    schedule.succeeded(5.0, mono=100, wall=900 * 7 + 300)  # 600 s of the quarter left
    assert not schedule.due(709)
    assert schedule.due(710)
    assert schedule.current(729) == 5.0
    assert schedule.current(730) is None


def test_requests_stay_a_minute_apart_near_the_quarter_hour():
    schedule = PriceSchedule()
    schedule.succeeded(5.0, mono=100, wall=899)
    assert schedule.next_fetch == 160


def test_without_clock():
    schedule = PriceSchedule()
    schedule.succeeded(5.0, mono=0, wall=None)
    assert schedule.next_fetch == 300
    assert schedule.current(899) == 5.0
    assert schedule.current(900) is None


def test_retries_back_off():
    schedule = PriceSchedule()
    delays = []
    for _ in range(5):
        schedule.failed(1000)
        delays.append(schedule.next_fetch - 1000)
    assert delays == [60, 120, 240, 300, 300]
