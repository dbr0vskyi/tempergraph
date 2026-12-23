from tally.stats import average


def test_average_of_numbers() -> None:
    assert average([2, 4]) == 3
