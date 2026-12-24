"""The export page is closed to strangers."""

from exportd.guards import require_token


def test_no_token_means_401():  # ACC-AC1
    assert require_token({}) == 401
    assert require_token({"X-Token": "wrong"}) == 401
