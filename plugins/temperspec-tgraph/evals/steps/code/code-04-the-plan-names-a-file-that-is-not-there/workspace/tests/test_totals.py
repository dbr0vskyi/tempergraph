from tally.totals import grand_total


def test_grand_total_adds_positive_amounts() -> None:
    assert grand_total([5, 2]) == 7
