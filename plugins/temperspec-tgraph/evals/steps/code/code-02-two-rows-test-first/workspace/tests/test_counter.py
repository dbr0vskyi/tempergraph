from tally.counter import count_words


def test_count_words_counts_each_word() -> None:
    assert count_words("a b a") == {"a": 2, "b": 1}
