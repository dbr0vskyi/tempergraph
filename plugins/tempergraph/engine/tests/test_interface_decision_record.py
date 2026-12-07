"""Task d1: the record of a decision given through an interface made for people, its pointer line, its index
row and the provenance spec that follows it. Each test carries the task's criterion (`AC <n>`)."""

from __future__ import annotations

import hashlib
import re

from tempergraph.audit.revisit import parse

from .conftest import DOCS

SLUG = "a-decision-given-through-an-interface-made-for-people-is-a-persons"
RECORD = f"{SLUG}.adr.md"
HOST_TURN = "a-relayed-decision-counts-as-a-persons-only-with-host-turn-evidence.adr.md"
SECTIONS = [
    "Context",
    "Current state",
    "Forces",
    "Options considered",
    "Decision",
    "Decision rationale",
    "Consequences",
    "Risks",
    "Assumptions",
    "Revisit when",
]


def _read(path: str) -> str:
    return (DOCS / path).read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    """The body of a `## <heading>` section, up to the next `## ` heading."""
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    assert m, f"no section {heading}"
    return m.group(1)


def _behaviour(text: str, ident: str) -> str:
    m = re.search(rf"^### {ident} .*?(?=^### |^## |\Z)", text, re.S | re.M)
    assert m, f"no behaviour {ident}"
    return m.group(0)


def test_ac1_the_record_holds_the_ten_sections_and_the_owners_decision() -> None:
    text = _read(f"adr/{RECORD}")
    headings = re.findall(r"^## (.+)$", text, re.M)
    assert headings == SECTIONS
    assert not any(line.startswith("| Status") for line in text.splitlines())
    options = re.findall(r"^### ", _section(text, "Options considered"), re.M)
    assert len(options) >= 2
    assert "html is for person, so in case decisions made from html it's human" in text
    decision = _section(text, "Decision")
    assert len(re.findall(r"^[1-5]\. ", decision, re.M)) == 5
    assert "What this record does not claim" in decision
    assert "`decided_by: person`" in decision
    assert "`resume`" in decision
    assert "who decided" in decision and "who started the interface" in decision
    assert f"({HOST_TURN})" in _section(text, "Context")


def test_ac2_the_host_turn_record_gains_one_pointer_line_under_its_title() -> None:
    lines = _read(f"adr/{HOST_TURN}").split("\n")
    assert lines[0].startswith("# ")
    assert lines[1] == ""
    assert lines[2] and RECORD in lines[2]
    assert lines[3] == ""
    assert lines[4] == "| | |"


def test_ac4_the_index_lists_the_record_with_its_decision_and_status() -> None:
    rows = [line for line in _read("adr/README.md").splitlines() if f"({RECORD})" in line]
    assert len(rows) == 1
    cells = [c.strip() for c in rows[0].strip().strip("|").split(" | ")]
    assert len(cells) == 3
    assert cells[1]
    assert cells[2] == "proposed"


def test_ac3_the_provenance_spec_states_the_interface_case_and_claims_no_missing_test() -> None:
    spec = _read("specs/caller-provenance.spec.md")
    assert "PRV-B23" not in spec and "PRV-AC7" not in spec

    b14 = _behaviour(spec, "PRV-B14")
    assert "`relay: interface`" in b14 and "`decided_by: person`" in b14 and RECORD in b14
    scenarios = re.findall(r"^- GIVEN ", b14, re.M)
    assert 2 <= len(scenarios) <= 3
    assert any("`agent`" in s and "`relay: interface`" in s for s in b14.splitlines() if s.startswith("- GIVEN "))

    b16 = _behaviour(spec, "PRV-B16")
    assert re.search(r"`none`,? (and )?`interface`", b16)
    assert "`claimed`" in _behaviour(spec, "PRV-B4")

    criteria = _section(spec, "Acceptance criteria")
    assert "`interface`" not in criteria and "page" not in criteria
    ac1 = next(line for line in criteria.splitlines() if line.startswith("- PRV-AC1 "))
    assert "every relay case of PRV-B4" in ac1

    questions = _section(spec, "Open questions")
    bullet = next(line for line in questions.splitlines() if "#355" in line)
    assert "`relay: interface`" in bullet and "no decision is recorded" in bullet

    overview = _read("specs/overview.spec.md")
    assert re.search(r"OVR-B8.*?only from a person", overview, re.S)


def test_ac5_the_record_and_the_spec_pass_the_existing_readers() -> None:
    assert RECORD.endswith(".adr.md")
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*\.adr\.md", RECORD)
    assert len(RECORD) <= 80
    triggers, _prose = parse(f"adr/{RECORD}", _read(f"adr/{RECORD}"))
    keys = {t.key for t in triggers}
    assert {"issue:355", "issue:356"} <= keys
    spec_path = DOCS / "specs" / "caller-provenance.spec.md"
    assert len(spec_path.read_text(encoding="utf-8").splitlines()) <= 400
    assert len(spec_path.read_bytes()) <= 30720


HOST_TURN_ACCEPTED_SHA256 = "1743a56a156c535bafee96c989f0b71cc7cc2d208646fc6a433ad0932f377f05"
RESTATED = [
    "records its decider apart from the caller (PRV-B14)",
    "for a person turn after the pause was shown and before the call",
    "matched locally, which of the open pauses' decision words it holds, never the text",
    "A turn that names the decision gives `person` (`turn_named`)",
    "a turn that names nothing checkable gives `person` (`turn_only`)",
    "no turn gives the agent's own (`claimed`)",
    "Widening tools needs `turn_named`.",
    "Nothing else is refused on this basis in the first release.",
]


def test_ac1_the_rule_for_a_relayed_decision_is_restated_whole() -> None:
    """Each sentence of the replaced record's decision has its clause in the new record's, limits included."""
    decision = _section(_read(f"adr/{RECORD}"), "Decision")
    paragraph = next(p for p in decision.split("\n\n") if "`--relayed`" in p)
    for clause in RESTATED:
        assert clause in paragraph, clause


def test_ac2_the_host_turn_record_is_as_accepted_apart_from_its_pointer_line() -> None:
    lines = (DOCS / "adr" / HOST_TURN).read_bytes().split(b"\n")
    accepted = b"\n".join(lines[:2] + lines[4:])
    assert hashlib.sha256(accepted).hexdigest() == HOST_TURN_ACCEPTED_SHA256
