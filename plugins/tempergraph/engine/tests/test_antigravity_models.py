"""Model binding of the `antigravity` executor (EAM-B1 to EAM-B6), on a recorded-shape listing."""

from __future__ import annotations

from pathlib import Path

import pytest

from tempergraph.executors import antigravity_models as m

LISTING_TEXT = (Path(__file__).parent / "fixtures" / "agy" / "listing" / "models.txt").read_text()
LISTING = m.parse_listing(LISTING_TEXT)


def test_eam_ac1_default_sizes_bind_listed_gemini_names_and_inherit_none() -> None:
    # EAM-AC1
    for size in ("small", "medium", "large"):
        name = m.default_binding(size)
        assert name is not None
        assert name in LISTING
        assert name.startswith("gemini-")
        assert m.check_model(name, LISTING) is None
    assert m.default_binding("inherit") is None
    assert [m.default_binding(s) for s in ("small", "medium", "large")] == [
        "gemini-helium-low", "gemini-4-neon-medium", "gemini-4-carbon-high"]


def test_eam_ac2_other_family_is_refused_naming_it() -> None:
    # EAM-AC2: the same check serves a default, a bindings row, an alias and a fallback alias.
    refusal = m.check_model("claude-sonnet-5-5-high", LISTING)
    assert refusal is not None
    assert refusal.code == "model_family"
    assert "claude" in refusal.reason
    other = m.check_model("other-1-medium", LISTING)
    assert other is not None
    assert other.code == "model_family"
    assert "unknown" in other.reason
    assert m.check_model("gemini-4-neon-high", LISTING) is None
    unlisted = m.check_model("gemini-9-none-high", LISTING)
    assert unlisted is not None
    assert unlisted.code == "model_unlisted"
    # the listing holds claude names too: the family check refuses them before the listing is read
    assert "claude-opus-5-5-high" in LISTING
    assert m.check_model("claude-opus-5-5-high", LISTING).code == "model_family"  # type: ignore[union-attr]


@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh"])
def test_eam_ac3_effort_is_the_suffix_of_the_passed_name(effort: str) -> None:
    # EAM-AC3
    passed = m.with_effort("gemini-4-neon-medium", effort)
    assert passed == f"gemini-4-neon-{effort}"
    assert m.check_effort("gemini-4-neon-medium", effort, LISTING) is None
    assert m.with_effort("gemini-4-neon-medium", None) == "gemini-4-neon-medium"


def test_eam_ac3_unlisted_effort_pair_is_refused_naming_both() -> None:
    # EAM-AC3
    refusal = m.check_effort("gemini-4-neon-medium", "max", LISTING)
    assert refusal is not None
    assert refusal.code == "effort_unlisted"
    assert "gemini-4-neon-medium" in refusal.reason
    assert "max" in refusal.reason


def test_eam_ac4_record_holds_asked_and_ran_model() -> None:
    # EAM-AC4
    record = m.model_record("gemini-4-neon-high", "gemini-4-neon-high")
    assert record["model"] == "gemini-4-neon-high"
    assert record["ran_model"] == "gemini-4-neon-high"
    none = m.model_record("gemini-4-neon-high", None)
    assert none["model"] == "gemini-4-neon-high"
    assert "ran_model" not in none


def test_eam_ac5_family_mismatch_is_marked_and_same_family_is_not() -> None:
    # EAM-AC5
    record = m.model_record("gemini-4-neon-high", "claude-sonnet-5-5-high")
    assert record["family_mismatch"] == {"asked": "gemini", "ran": "claude"}
    same = m.model_record("gemini-4-neon-high", "gemini-helium-low")
    assert "family_mismatch" not in same
    assert m.family_mismatch("gemini-4-neon-high", None) is None
