"""A discount code in capital letters."""

from shop.discount import percent_off


def test_a_capital_code_is_accepted():  # DSC-AC1
    assert percent_off("SPRING") == percent_off("spring") == 10
