"""What a cost rule's finding and a corroborated review finding put into a report passes the loop's gate
(LCR-B5, ALN-B34, LRF-B1, LRF-B3, LRF-B4, LRG-B2): ids, closed words and numbers, never a free word."""

from __future__ import annotations

from typing import Any

from tempergraph.improve import causes, filing, lenses, report_sets
from tempergraph.improve.artifact import CATEGORIES
from tempergraph.improve.filing import Candidate, Decision

from .test_filing import declared_names, finding
from .test_loop_title_key_ids import bare

C = "zq9canary"
KEY = "sk-" + "a1" * 12  # shaped like a credential


def _body(f: dict[str, Any], lens: str, declared_extra: dict[str, Any] | None = None) -> str:
    cand = Candidate(finding=f, lens=lens, request_digest="r1", declared={**declared_names(f), **(declared_extra or {})},
                     threads_final=10)
    return filing.body(Decision(action="file", reason="cost_rule", candidate=cand, repo="team/notes"))


def test_a_figure_name_and_an_arm_that_the_gate_does_not_admit_are_in_no_report() -> None:  # LCR-AC7
    f = finding(cause="cost_first_attempt_share", lens="cost", rule="first_attempt_share", files=True,
                figures={"share": 0.5, "usd_per_run": 2.0, "share.finalizer": 0.1, f"share.{C}": 0.3, C: 4,
                         "runs": True, "pass_rate": "high"})
    text = _body(f, "cost", {"units": ["draft", "finalizer"]})
    assert "`share` 0.5" in text and "`usd_per_run` 2.0" in text and "`share.finalizer` 0.1" in text
    assert C not in text and "high" not in text and "`runs` True" not in text


def test_what_corroborated_an_observation_is_a_word_of_its_closed_list() -> None:  # ALN-AC24
    ok = finding(cause="artifact_observation:prompt_gap", lens="artifact", corroborated_by="finding:check_fail")
    assert "corroborated by `finding:check_fail`" in _body(ok, "artifact")
    for word in (C, "finding:" + C, "finding:check fail"):
        bad = finding(cause="artifact_observation:prompt_gap", lens="artifact", corroborated_by=word)
        assert C not in _body(bad, "artifact") and "corroborated by" not in _body(bad, "artifact")


def test_the_runs_of_a_finding_are_ids_and_a_credential_shaped_one_is_not_written() -> None:  # SRV-AC11
    f = finding(cause="review_repeat:prompt_misread", lens="review", runs=["G-0", "G-1", KEY, "has space"])
    text = _body(f, "review")
    assert "runs `G-0`, `G-1`" in text and KEY not in text and "has space" not in text


def test_the_category_of_an_artifact_observation_is_a_closed_word_in_the_title() -> None:  # ALN-AC24
    f = finding(cause=f"artifact_observation:{C}", lens="artifact")
    assert C not in filing.title(f) and bare(filing.title(f)).endswith("artifact_observation:redacted")
    g = finding(cause="artifact_observation:prompt_gap", lens="artifact")
    assert bare(filing.title(g)).endswith("artifact_observation:prompt_gap")


def test_the_closed_lists_hold_what_the_engine_writes() -> None:  # LRF-AC9
    assert set(CATEGORIES) == set(report_sets.ARTIFACT_CATEGORIES)
    assert set(lenses.FIGURE_KEYS) | {"cost_per_run_usd"} == set(report_sets.FIGURE_BASES)
    assert set(causes.DETAIL_WORDS["artifact_observation"]) == set(CATEGORIES)
    assert {"review", "artifact", "cost"} <= report_sets.closed("lens")
    assert {"repeat", "review_repeat", "finding:check_fail"} <= report_sets.closed("corroborated_by")
