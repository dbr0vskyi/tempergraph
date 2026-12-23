from tally.counter import count_words


def test_count_words_counts_each_word() -> None:  # CTR-AC1
    assert count_words("A a") == {"a": 2}


def test_count_words_cuts_at_white_space() -> None:  # CTR-AC2
    assert set(count_words("a  b")) == {"a", "b"}
