"""Task d2: the record of the owner's loop-reporting decisions, its pointer line under the record it replaces, its
index row and the marks of the seven specs. Each test carries the task's criterion (`AC <n>`)."""

from __future__ import annotations

import hashlib
import re

from tempergraph.audit.revisit import parse

from .conftest import DOCS

SLUG = "loop-reports-go-upstream-by-default-in-a-published-form-behind-a-gate"
RECORD = f"{SLUG}.adr.md"
REPLACED = "one-loop-issue-per-cause-read-from-the-label-list"
RUN_STORE = "improvement-data-is-a-requirement-on-the-run-store"
OBSERVABILITY = "own-observability-first-export-deferred"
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

# Facts about the base branch (commit 3d645c33), read once with `git show`; the tests run no git.
REPLACED_ACCEPTED_SHA256 = "54e620816b3b0fe31c86258a79f1d189fa747937273b149a2288757b655f2e5c"
RUN_STORE_SHA256 = "200fbaad493a5aff7556848bb8d19f8c62d53f48ed34b9a1eec27c115ab92f0d"
OBSERVABILITY_SHA256 = "d75799de52a867f69ef1ab7aa23ef39dc23e8c48289fd76eeb712323582f9a37"
RUN_STORE_ROW = (
    "| [`improvement-data-is-a-requirement-on-the-run-store`](improvement-data-is-a-requirement-on-the-run-store.adr.md)"
    " | The loop states its data needs as requirements on the shared run store | proposed |"
)
OBSERVABILITY_ROW = (
    "| [`own-observability-first-export-deferred`](own-observability-first-export-deferred.adr.md)"
    " | Ship tempergraph's own observability first, capture everything locally, defer third-party export | accepted |"
)


def _read(path: str) -> str:
    return (DOCS / path).read_text(encoding="utf-8")


def _section(text: str, heading: str) -> str:
    """The body of a `## <heading>` section, up to the next `## ` heading."""
    m = re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.S | re.M)
    assert m, f"no section {heading}"
    return m.group(1)


def test_ac1_the_record_holds_the_ten_sections_and_the_owners_decisions() -> None:
    text = _read(f"adr/{RECORD}")
    assert re.findall(r"^## (.+)$", text, re.M) == SECTIONS
    assert not any(line.startswith("| Status") for line in text.splitlines())

    options = _section(text, "Options considered")
    blocks = re.split(r"^### ", options, flags=re.M)[1:]
    assert len(blocks) >= 2
    assert all("How it works:" in block for block in blocks)

    decision = _section(text, "Decision")
    assert decision.lstrip().startswith("We will take option C")
    assert len(re.findall(r"^[1-7]\. ", decision, re.M)) == 7
    assert not re.search(r"^8\. ", decision, re.M)
    for mode in ("`on`", "`review`", "`off`"):
        assert mode in decision
    assert "An agent may report and may confirm." in decision
    assert "No daily cap" in decision
    assert "in the loop's own flow, not a shell hook" in decision
    assert "deny-scan" in decision and "fails closed" in decision
    assert "never blocks" in decision
    assert "Written by tempergraph's improvement loop (unconfirmed)." in decision
    assert "Written by tempergraph's improvement loop (confirmed)." in decision
    assert "the published form of a report, a gate in the loop's own flow that fails closed" in decision
    assert "the visibility of every report, not consent" in decision

    context = _section(text, "Context")
    for words in (
        "without findings for engine it will not progress/be improved",
        "keep everywhere",
        '"both"',
        "do not set cap.",
        "notice every time, non blocking always",
        "shorter line",
    ):
        assert words in context, words


def test_ac2_the_record_replaces_one_record_and_leaves_the_other_two_as_accepted() -> None:
    text = _read(f"adr/{RECORD}")
    context = _section(text, "Context")
    assert re.search(rf"replaces \[`{REPLACED}`\]\({REPLACED}\.adr\.md\)", context)
    tail = context[context.index("Two records") :]
    assert f"({RUN_STORE}.adr.md)" in tail and f"({OBSERVABILITY}.adr.md)" in tail
    assert "stay as accepted" in tail
    assert "A loop report is neither kind of row." in tail

    decision = _section(text, "Decision")
    for clause in (
        "keyed by its cause without the unit",
        "read from the label list and matched on the machine",
        "fixed record keys",
        "holds a space or a slash is left out",
        "ISS-B7 to ISS-B10",
        "Changed in it: the cause sentence of point 3 is the one field of free text.",
    ):
        assert clause in decision, clause

    lines = (DOCS / "adr" / f"{REPLACED}.adr.md").read_bytes().split(b"\n")
    assert lines[0].startswith(b"# ")
    assert lines[1] == b""
    assert lines[2].startswith(b"Replaced by") and RECORD.encode() in lines[2]
    assert lines[3] == b""
    assert lines[4] == b"## Context"
    accepted = b"\n".join(lines[:2] + lines[4:])
    assert hashlib.sha256(accepted).hexdigest() == REPLACED_ACCEPTED_SHA256

    for stem, digest in ((RUN_STORE, RUN_STORE_SHA256), (OBSERVABILITY, OBSERVABILITY_SHA256)):
        raw = (DOCS / "adr" / f"{stem}.adr.md").read_bytes()
        # a pointer paragraph (title, blank, `Stands beside ...`, blank) may be added; the body stays byte for byte
        head = raw.split(b"\n")
        if len(head) > 3 and head[2].startswith(b"Stands beside") and head[3] == b"":
            raw = b"\n".join(head[:2] + head[4:])
        assert hashlib.sha256(raw).hexdigest() == digest, stem

    naming = sorted(
        p.name for p in (DOCS / "adr").iterdir() if p.name != RECORD and RECORD in p.read_text(encoding="utf-8")
    )
    # AC 2 (LRRP-AC2): the records of the change that adds the place of a finding name the accepted record too
    assert naming == sorted(
        [
            f"{REPLACED}.adr.md",
            "README.md",
            "a-loop-finding-files-on-a-second-run-or-a-remedy-rule.adr.md",
            "a-named-duplicate-binds-on-any-close-and-no-count-holds-a-sighting.adr.md",  # AC 11
            "a-report-to-the-runs-own-repository-may-hold-the-path-of-a-finding.adr.md",
        ]
    )


# spec stem -> (ids named by a mark, the request that moves them). A mark stands while its request is not built: the
# marks of the repeat and environment rule (SIL-B11, FFD-B11, FFD-B15, FFD-B18, FRC-B1, FRC-B19, FRC-B20) left their
# specs with the change that built the rule, the mark of the first line's wording (LIT-B1) left `loop-issue-text`
# with the change that reworded the line, and the mark of the default cap (ICAP-B1, ICAP-B2) left `loop-issue-cap`
# with the change that removed the default.
MARKS: dict[str, list[tuple[list[str], str]]] = {
    "self-improvement": [(["SIL-B11"], "f2b")],
    "loop-issues": [(["ISS-B8", "ISS-B11"], "f1a"), (["ISS-B10"], "f2a")],
    "security": [(["SEC-B9"], "f2a")],
}


def test_ac3_each_spec_marks_the_behaviours_that_change_with_a_queued_request() -> None:
    for stem, marks in MARKS.items():
        path = DOCS / "specs" / f"{stem}.spec.md"
        text = path.read_text(encoding="utf-8")
        headings = re.findall(r"^## (.+)$", text, re.M)
        assert headings[-1] == "Open questions", stem
        items = [
            line
            for line in _section(text, "Open questions").splitlines()
            if line.startswith("- Not built yet:") and RECORD in line
        ]
        assert items, stem
        for line in items:
            assert line.endswith("Owner: engine owner."), line
            assert f"(../adr/{RECORD})" in line
            assert not re.search(r"\b[A-Z]+-AC\d+", line), line
            assert "SIL-B18" not in line and "FFD-B8" not in line, line
        for ids, request in marks:
            hit = [
                line
                for line in items
                if all(i in line for i in ids) and (f"request `{request}`" in line or f"with `{request}`" in line)
            ]
            assert hit, (stem, ids, request)
        assert len(path.read_bytes()) <= 30720, stem
        assert len(text.splitlines()) <= 400, stem


def test_ac4_the_index_lists_the_record_with_its_decision_status_and_replaced_record() -> None:
    lines = _read("adr/README.md").splitlines()
    rows = [line for line in lines if f"({RECORD})" in line]
    assert len(rows) == 1
    cells = [c.strip() for c in rows[0].strip().strip("|").split(" | ")]
    assert len(cells) == 3
    assert cells[1]
    assert f"`{REPLACED}`" in cells[1]
    assert RUN_STORE not in cells[1] and OBSERVABILITY not in cells[1]
    assert cells[2] == "proposed"
    assert RUN_STORE_ROW in lines
    assert OBSERVABILITY_ROW in lines


def test_ac5_the_record_passes_the_existing_readers() -> None:
    assert re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*\.adr\.md", RECORD)
    assert len(RECORD) <= 80
    triggers, _prose = parse(f"adr/{RECORD}", _read(f"adr/{RECORD}"))
    assert {"issue:367", "issue:368"} <= {t.key for t in triggers}
    tests = DOCS.parent / "engine" / "tests"
    for name in (
        "test_contract_tables.py",
        "test_decision_revisit.py",
        "test_spec_form.py",
        "test_spec_budget.py",
        "test_docs.py",
        "test_interface_decision_record.py",
    ):
        assert (tests / name).is_file(), name
