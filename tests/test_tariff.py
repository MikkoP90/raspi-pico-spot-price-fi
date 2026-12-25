import pytest

from tariff import total_price


@pytest.mark.parametrize(
    "spot, expected",
    [
        (5.0, 11.507875),
        (0.0, 6.507875),
        (-10.0, -3.492125),
        (150.0, 156.507875),
    ],
)
def test_total_price(spot, expected):
    assert total_price(spot, 0.5, 3.09, 2.917875) == pytest.approx(expected)
