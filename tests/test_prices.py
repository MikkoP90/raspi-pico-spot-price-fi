import calendar
import json
from pathlib import Path

import pytest

from prices import (
    PORSSISAHKO_URL,
    SPOT_HINTA_URL,
    fetch_prices,
    parse_porssisahko,
    parse_spot_hinta,
    parse_time,
    to_epoch,
)

FIXTURES = Path(__file__).parent / "fixtures"
START = 1767261600  # 2026-01-01T10:00:00Z
# Made-up values in the same shape as the live responses in fixtures/.
PORSSISAHKO = {"prices": [{"price": 2.5, "startDate": "2026-01-01T10:00:00.000Z"}]}
SPOT_HINTA = [{"DateTime": "2026-01-01T12:00:00+02:00", "PriceWithTax": 0.03}]


class Response:
    def __init__(self, body, status=200):
        self.status_code = status
        self.body = body
        self.closed = False

    def json(self):
        return self.body

    def close(self):
        self.closed = True


def getter(responses, calls):
    def get(url, timeout):
        calls.append(url)
        result = responses[url]
        if isinstance(result, Exception):
            raise result
        return result

    return get


@pytest.mark.parametrize(
    "parts",
    [(1970, 1, 1, 0, 0, 0), (2000, 2, 29, 12, 30, 5), (2026, 3, 1, 0, 0, 0), (2100, 12, 31, 23, 59, 59)],
)
def test_to_epoch(parts):
    assert to_epoch(*parts) == calendar.timegm(parts)


@pytest.mark.parametrize(
    "text",
    ["2026-01-01T10:00:00.000Z", "2026-01-01T12:00:00+02:00", "2026-01-01T07:00:00-03:00"],
)
def test_parse_time(text):
    assert parse_time(text) == START


def test_live_responses_agree():
    """Saved on 25 December 2026. Both cover the quarter hour from 20:30 UTC."""
    latest = json.loads((FIXTURES / "porssisahko_latest.json").read_text())
    forward = json.loads((FIXTURES / "spot_hinta_forward.json").read_text())
    ours, theirs = parse_porssisahko(latest), parse_spot_hinta(forward)
    assert len(ours) == 192
    assert ours[parse_time("2026-12-25T20:30:00Z")] == pytest.approx(2.379)
    for start, price in theirs.items():
        assert ours[start] == pytest.approx(price, abs=0.001)


def test_primary_source_is_enough():
    calls = []
    response = Response(PORSSISAHKO)
    assert fetch_prices(getter({PORSSISAHKO_URL: response}, calls)) == {START: 2.5}
    assert calls == [PORSSISAHKO_URL]
    assert response.closed


@pytest.mark.parametrize("failure", [OSError("down"), Response({}, 500), Response({})])
def test_falls_back_when_primary_fails(failure):
    responses = {PORSSISAHKO_URL: failure, SPOT_HINTA_URL: Response(SPOT_HINTA)}
    assert fetch_prices(getter(responses, [])) == {START: pytest.approx(3.0)}


def test_both_sources_down():
    responses = {PORSSISAHKO_URL: OSError(), SPOT_HINTA_URL: OSError()}
    assert fetch_prices(getter(responses, [])) is None


@pytest.mark.parametrize("bad", ["nan", "inf", "-inf", float("nan"), 1e400, 601, -101, None])
def test_bad_prices_are_left_out(bad):
    good = PORSSISAHKO["prices"][0]
    other = {"price": bad, "startDate": "2026-01-01T10:15:00.000Z"}
    if bad is not None:
        assert parse_porssisahko({"prices": [good, other]}) == {START: 2.5}
    responses = {PORSSISAHKO_URL: Response({"prices": [other]}), SPOT_HINTA_URL: OSError()}
    assert fetch_prices(getter(responses, [])) is None
