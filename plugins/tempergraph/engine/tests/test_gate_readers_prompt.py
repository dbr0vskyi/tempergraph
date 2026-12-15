"""The `Reader results` block of the judge's prompt and the 4,000-character cut (RDR-AC6, RDR-AC12, RDR-AC11)."""

from __future__ import annotations

from tempergraph.contracts import CheckResult, Criterion, GateSpec
from tempergraph.run.judging import JudgeInputs, ReaderOutcome, render_judge

GATE = GateSpec(criteria=(Criterion(text="file written", id="c-file"),))
HEADING = "Reader results"


def prompt(evidence: str = "", readers: tuple[ReaderOutcome, ...] | None = None) -> str:
    check = CheckResult(result="PASS", evidence=evidence) if evidence else None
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


def test_no_readers_no_heading_and_same_prompt() -> None:
    """RDR-AC11"""
    base = prompt("EVIDENCE")
    assert HEADING not in base
    assert prompt("EVIDENCE", ()) == base
