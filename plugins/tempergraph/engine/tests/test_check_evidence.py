"""CEV-B1: a check's evidence over the stored limit is stored once, as head and tail around one marker."""

from __future__ import annotations

import re
from pathlib import Path

from tempergraph.contracts import CheckResult
from tempergraph.run import checks
from tempergraph.run.checks import normalise, repeat_key
from tempergraph.security.scrub import head_tail

MARKER = re.compile(r"⟨… (\d+) chars omitted …⟩")
RUN_DIR = Path(checks.__file__).parent


def _stored(evidence: str) -> str:
    out, _ = normalise(CheckResult(result="PASS", evidence=evidence))
    return out.evidence


def test_cev_ac1_evidence_within_limit_is_stored_unchanged() -> None:
    # CEV-AC1, AC 1
    assert _stored("a" * 8000) == "a" * 8000
    assert _stored("") == ""
    assert _stored("é" * 8000) == "é" * 8000


def test_cev_ac1_evidence_over_limit_is_cut_once_at_a_marker() -> None:
    # CEV-AC1, AC 1, AC 4
    long = "a" * 8001
    stored = _stored(long)
    assert len(stored) <= 8000
    assert "⟨… 41 chars omitted …⟩" in stored
    assert len(MARKER.findall(stored)) == 1
    assert stored.startswith("a" * 3980) and stored.endswith("a" * 3980)

    text = "a" + "m" * 29_998 + "z"
    stored = _stored(text)
    assert stored[0] == "a" and stored[-1] == "z"
    assert MARKER.findall(stored) == ["22040"]
    assert len(stored) <= 8000

    multi = _stored("é" * 8001)
    assert len(multi) <= 8000 and MARKER.findall(multi) == ["41"]


def test_cev_ac1_value_across_the_cut_is_in_no_part() -> None:
    # CEV-AC1, AC 1: scrubbed whole before the cut
    secret = "sk-ant-" + "Q7x" * 12
    text = "x" * 3970 + " " + secret + " " + "y" * 9000
    stored = _stored(text)
    assert "sk-ant-" not in stored
    assert "Q7xQ7x" not in stored
    assert MARKER.search(stored)


def test_cev_ac1_head_tail_total_names_the_whole() -> None:
    # CEV-AC1, AC 1
    text = "b" * 500
    cut = head_tail(text, 100, total=9000)
    n = int(MARKER.search(cut).group(1))  # type: ignore[union-attr]
    assert n == 9000 - (len(cut) - len(MARKER.search(cut).group(0)))  # type: ignore[union-attr]
    assert head_tail(text, 100) == head_tail(text, 100, total=None)
    assert MARKER.search(head_tail(text, 100)).group(1) == str(500 - 60)  # type: ignore[union-attr]


def test_cev_ac1_the_limit_stands_in_one_place_and_cites_cev_b1() -> None:
    # CEV-AC1, AC 4
    assert checks.EVIDENCE_STORED_LIMIT == 8000
    line = next(ln for ln in Path(checks.__file__).read_text().splitlines() if ln.startswith("EVIDENCE_STORED_LIMIT"))
    assert "CEV-B1" in line
    for path in RUN_DIR.glob("*.py"):
        for ln in path.read_text().splitlines():
            if path.name == "checks.py" and ln.startswith("EVIDENCE_STORED_LIMIT"):
                continue
            if re.search(r"evidence", ln, re.I) and re.search(r"\b8_?000\b", ln):
                raise AssertionError(f"{path.name}: {ln.strip()}")


def test_cev_ac1_repeat_key_of_identical_evidence_stays_the_same() -> None:
    # CEV-AC1, AC 6 (guard)
    a = _stored("p" * 12_345)
    b = _stored("p" * 12_345)
    assert repeat_key([], a) == repeat_key([], b)
    assert repeat_key([], a) != repeat_key([], _stored("p" * 12_000 + "q" * 345))
    assert repeat_key([{"criterion": "c", "place": "p", "message": "m"}], a)[0] == "findings"


def test_cev_ac1_result_words_and_environmental_pass_through() -> None:
    # CEV-AC1, AC 6 (guard)
    out, _ = normalise(CheckResult(result="FAIL", evidence="e" * 9000, environmental=True))
    assert out.result == "FAIL" and out.environmental is True
    out, _ = normalise(CheckResult(result="PASS", evidence="ok"))
    assert out.result == "PASS" and out.environmental is False


def test_the_retry_prompt_counts_what_was_left_out_of_the_whole() -> None:
    # CEV-AC1, RDR-B20: the stored copy is cut again for the retry prompt, and its one marker names the whole
    from tempergraph.render.prompt import AttemptContext, _retry_block

    def block_of(evidence: str) -> str:
        res, _ = normalise(CheckResult(result="PASS", evidence=evidence))
        return _retry_block(AttemptContext(template="t", fields={}, retry=True, check_evidence=res.evidence,
                                           check_evidence_omitted=res.evidence_omitted))

    text = "a" * 100 + "FACT-MIDDLE" + "b" * 19_889
    assert MARKER.findall(block_of(text)) == [str(len(text) - 1960)]
    assert MARKER.findall(block_of("c" * 5000)) == ["3040"]


def test_normalise_sets_the_count_only_over_the_limit() -> None:
    # CEV-AC5, AC 1: the count is the scrubbed length minus the kept 7,960, and only when over 8,000
    for n in (0, 7999, 8000):
        assert normalise(CheckResult(result="PASS", evidence="d" * n))[0].evidence_omitted == 0
    for n in (8001, 20_000):
        assert normalise(CheckResult(result="PASS", evidence="d" * n))[0].evidence_omitted == n - 7960
