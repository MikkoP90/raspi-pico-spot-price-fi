import json
from pathlib import Path

import pytest

from prices import (
    PORSSISAHKO_URL,
    SPOT_HINTA_URL,
    fetch_price,
    parse_porssisahko,
    parse_spot_hinta,
)

FIXTURES = Path(__file__).parent / "fixtures"

# Made-up values in the same shape as the live responses in fixtures/.
SPOT_HINTA = {
    "Rank": 3,
    "DateTime": "2026-10-12T00:30:00+03:00",
    "PriceNoTax": 0.03,
    "PriceWithTax": 0.03765,
}
PORSSISAHKO = {
    "prices": [
        {"price": 2.5, "startDate": "2026-01-01T10:15:00.000Z", "endDate": "2026-01-01T10:30:00.000Z"},
        {"price": -0.5, "startDate": "2026-01-01T10:00:00.000Z", "endDate": "2026-01-01T10:15:00.000Z"},
    ]
}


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
    "now, expected",
    [
        ("2026-01-01T10:00:00.000Z", -0.5),
        ("2026-01-01T10:14:59.000Z", -0.5),
        ("2026-01-01T10:15:00.000Z", 2.5),
        ("2026-01-01T10:30:00.000Z", None),
    ],
)
def test_porssisahko_picks_the_entry_for_now(now, expected):
    assert parse_porssisahko(PORSSISAHKO, now) == expected


def test_primary_source_is_enough():
    calls = []
    response = Response(SPOT_HINTA)
    price = fetch_price(getter({SPOT_HINTA_URL: response}, calls), None)
    assert price == pytest.approx(3.765)
    assert calls == [SPOT_HINTA_URL]
    assert response.closed


@pytest.mark.parametrize("failure", [OSError("down"), Response({}, 500), Response({})])
def test_falls_back_when_primary_fails(failure):
    responses = {SPOT_HINTA_URL: failure, PORSSISAHKO_URL: Response(PORSSISAHKO)}
    assert fetch_price(getter(responses, []), "2026-01-01T10:20:00.000Z") == 2.5


def test_no_fallback_without_a_clock():
    calls = []
    assert fetch_price(getter({SPOT_HINTA_URL: OSError()}, calls), None) is None
    assert calls == [SPOT_HINTA_URL]


def test_both_sources_down():
    responses = {SPOT_HINTA_URL: OSError(), PORSSISAHKO_URL: OSError()}
    assert fetch_price(getter(responses, []), "2026-01-01T10:20:00.000Z") is None


@pytest.mark.parametrize(
    "now",
    ["2026-12-25T20:30:00.000Z", "2026-12-25T20:44:59.000Z"],
)
def test_live_responses_agree(now):
    """Saved on 25 December 2026 during the quarter hour starting 20:30 UTC."""
    spot = json.loads((FIXTURES / "spot_hinta_just_now.json").read_text())
    latest = json.loads((FIXTURES / "porssisahko_latest.json").read_text())
    assert parse_spot_hinta(spot) == pytest.approx(2.379)
    assert parse_porssisahko(latest, now) == pytest.approx(2.379)


@pytest.mark.parametrize("bad", ["nan", "inf", "-inf", float("nan"), 1e400, 6.01, -1.01, None])
def test_impossible_primary_price_uses_the_fallback(bad):
    responses = {
        SPOT_HINTA_URL: Response({"PriceWithTax": bad}),
        PORSSISAHKO_URL: Response(PORSSISAHKO),
    }
    assert fetch_price(getter(responses, []), "2026-01-01T10:20:00.000Z") == 2.5


@pytest.mark.parametrize("bad", ["nan", "inf", 601, -101])
def test_impossible_fallback_price_is_rejected(bad):
    entry = dict(PORSSISAHKO["prices"][0], price=bad)
    responses = {SPOT_HINTA_URL: OSError(), PORSSISAHKO_URL: Response({"prices": [entry]})}
    assert fetch_price(getter(responses, []), "2026-01-01T10:20:00.000Z") is None
