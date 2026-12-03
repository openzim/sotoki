import pytest

from sotoki.renderer import number_format_short


@pytest.mark.parametrize(
    "number, expected",
    [
        (950, "950"),
        (10000, "10,000"),
        (10001, "10k"),
        (15000, "15k"),
        (25400, "25.4k"),
        (99999, "100k"),
        (250000, "250k"),
        (999949, "999.9k"),
        (999950, "1M"),
        (999999, "1M"),
        (1000000, "1M"),
        (1000001, "1M"),
        (1500000, "1.5M"),
        (12345678, "12.3M"),
        (999999850000, "999,999.8M"),
        (2000000000000, "2,000,000M"),
    ],
)
def test_number_format_short(number, expected):
    assert number_format_short(number) == expected
