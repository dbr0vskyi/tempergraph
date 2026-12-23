"""Which archives `sweep` removes."""

from vault.sweep import is_stale


def test_only_archives_over_thirty_days_are_stale():  # SWP-AC1
    assert is_stale(31)
    assert not is_stale(30)
    assert not is_stale(2)
