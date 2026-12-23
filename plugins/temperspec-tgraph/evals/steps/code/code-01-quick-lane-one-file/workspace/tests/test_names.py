from tally.names import normalise


def test_normalise_lowercases() -> None:
    assert normalise("Ann") == "ann"
