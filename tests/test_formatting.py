import pytest

from formatting import ERROR, STARTING, format_price, to_segments


@pytest.mark.parametrize(
    "price, expected",
    [
        (12.34, "12.34"),
        (5, " 5.00"),
        (0.1, " 0.10"),
        (0, " 0.00"),
        (-0.001, " 0.00"),
        (99.99, "99.99"),
        (99.996, "100.0"),
        (123.4, "123.4"),
        (999.96, "1000"),
        (-1.23, "-1.23"),
        (-9.99, "-9.99"),
        (-9.996, "-10.0"),
        (-12.3, "-12.3"),
        (-100, "-100"),
        (10000, ERROR),
        (-1000, ERROR),
    ],
)
def test_format_price(price, expected):
    assert format_price(price) == expected


@pytest.mark.parametrize("price", [-999, -55.5, -3.5, 0, 7.77, 42, 512, 9999])
def test_formatted_price_fills_four_digits(price):
    assert len(to_segments(format_price(price))) == 4


def test_dot_is_lit_on_the_digit_before_it():
    assert to_segments("12.34") == [0x06, 0x5B | 0x80, 0x4F, 0x66]


@pytest.mark.parametrize("text", [STARTING, ERROR])
def test_status_texts_can_be_shown(text):
    assert len(to_segments(text)) == 4
