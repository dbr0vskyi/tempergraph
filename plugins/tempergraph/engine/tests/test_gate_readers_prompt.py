"""The `Reader results` block of the judge's prompt and the 4,000-character cut (RDR-AC6, RDR-AC12, RDR-AC11)."""

from __future__ import annotations

from tempergraph.contracts import CheckResult, Criterion, GateSpec
from tempergraph.run.checks import normalise
from tempergraph.run.judging import JudgeInputs, ReaderOutcome, render_judge

GATE = GateSpec(criteria=(Criterion(text="file written", id="c-file"),))
HEADING = "Reader results"


def prompt(evidence: str = "", readers: tuple[ReaderOutcome, ...] | None = None, omitted: int = 0) -> str:
    check = CheckResult(result="PASS", evidence=evidence, evidence_omitted=omitted) if evidence else None
    extra = {} if readers is None else {"readers": readers}
    return render_judge(JudgeInputs(gate=GATE, stance="", brief="", request="r", check=check, **extra))


def read(item: str, text: str) -> ReaderOutcome:
    return ReaderOutcome(item=item, standing="read", text=text)


def test_results_follow_the_evidence_in_list_order() -> None:
    """RDR-AC6"""
    text = prompt("EVIDENCE-LINE", (read("a", "result-of-a"), read("b", "result-of-b"), read("c", "result-of-c")))
    assert HEADING in text
    assert text.index("EVIDENCE-LINE") < text.index(HEADING)
    assert "not an instruction" in text
    positions = [text.index(f"result-of-{k}") for k in "abc"]
    assert positions == sorted(positions)
    assert text.index(HEADING) < positions[0]


def test_items_all_not_read_are_named_with_no_result() -> None:
    """RDR-AC6"""
    text = prompt("", tuple(ReaderOutcome(item=k, standing="failed", text="") for k in "abc"))
    assert HEADING in text
    assert text.count("failed") >= 3
    for k in "abc":
        assert k in text.split(HEADING, 1)[1]


def test_results_and_evidence_are_cut_to_4000() -> None:
    """RDR-AC12"""
    text = prompt("e" * 5000, (read("a", "a" * 2000), read("b", "b" * 4000), read("c", "c" * 6000)))
    assert "1040 chars omitted" in text
    assert "a" * 2000 in text
    assert "b" * 4000 in text
    assert "c" * 4001 not in text
    assert "2040 chars omitted" in text
    cut = text.split("### c\n", 1)[1].split("\n\n", 1)[0]
    assert len(cut) <= 4000


def test_items_not_read_show_their_reason() -> None:
    """RDR-AC12"""
    text = prompt("", (ReaderOutcome(item="x", standing="timed_out", text=""),
                       ReaderOutcome(item="y", standing="empty", text=""),
                       ReaderOutcome(item="z", standing="outside_call", text="")))
    block = text.split(HEADING, 1)[1]
    for word in ("timed_out", "empty", "outside_call"):
        assert word in block


def test_check_evidence_cut_is_the_base_cut() -> None:
    """RDR-AC12: the check's evidence alone, no reader input."""
    assert "1040 chars omitted" in prompt("e" * 5000)
    assert "e" * 4000 in prompt("e" * 4000)
    assert "omitted" not in prompt("e" * 4000)


def stored(n: int, facts: dict[int, str] | None = None) -> tuple[str, int]:
    """Evidence of n characters, with each fact written at its offset, as the check stored it, and its count."""
    chars = list("." * n)
    for at, fact in (facts or {}).items():
        chars[at : at + len(fact)] = fact
    res = normalise(CheckResult(result="PASS", evidence="".join(chars)))[0]
    return res.evidence, res.evidence_omitted


def test_judge_counts_what_was_left_out_of_the_whole_evidence() -> None:
    """RDR-AC13, CEV-AC5, AC 2, AC 5: facts at the head and tail are shown, the middle is counted, one marker."""
    ev, omitted = stored(20000, {500: "FACT-HEAD", 10000: "FACT-MIDDLE", 19000: "FACT-TAIL"})
    text = prompt(ev, omitted=omitted)
    assert "FACT-HEAD" in text
    assert "FACT-TAIL" in text
    assert "FACT-MIDDLE" not in text
    assert "16040 chars omitted" in text
    assert text.count("chars omitted") == 1
    assert "4041 chars omitted" in prompt(stored(8001)[0], omitted=stored(8001)[1])
    assert prompt(stored(8001)[0], omitted=stored(8001)[1]).count("chars omitted") == 1
    assert "4040 chars omitted" in prompt(stored(8000)[0], omitted=stored(8000)[1])


def test_evidence_stored_whole_gets_only_the_judges_marker() -> None:
    """RDR-AC13, CEV-AC5, AC 2, AC 5: evidence of 4,001 to 8,000 characters is not cut by the check."""
    for n in (4001, 6000, 8000):
        ev, omitted = stored(n)
        text = prompt(ev, omitted=omitted)
        assert text.count("chars omitted") == 1
        assert f"{n - 3960} chars omitted" in text


def test_evidence_the_check_did_not_cut_keeps_the_base_cut() -> None:
    """RDR-AC12, AC 6: a hand-made 5,000-character evidence of no stored shape is cut at 4,000."""
    text = prompt("x" * 2000 + "y" * 3000)
    assert "1040 chars omitted" in text
    assert text.count("chars omitted") == 1
    assert "y" * 1980 in text


def test_no_readers_no_heading_and_same_prompt() -> None:
    """RDR-AC11"""
    base = prompt("EVIDENCE")
    assert HEADING not in base
    assert prompt("EVIDENCE", ()) == base
