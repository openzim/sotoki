import pytest

from sotoki.renderer import number_format_short


@pytest.mark.parametrize(
    "number, expected",
    [
        (950, "950"),
        (10000, "10,000"),
        (15000, "15k"),
        (25400, "25.4k"),
        (99999, "100k"),
        (250000, "250k"),
        (1500000, "1.5M"),
        (12345678, "12.3M"),
    ],
)
def test_number_format_short(number, expected):
    assert number_format_short(number) == expected
