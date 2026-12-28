"""The prompt audit knows both sets of tool names of an executor and the tools it never grants (PRA-B15, PRA-B16).

Each test carries the spec criterion it proves and the task criterion (`AC <n>`) of the task that asked for it.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from tempergraph.api import Gate, Routing, Step, Workflow
from tempergraph.audit import AuditContext, audit
from tempergraph.contracts import WorkflowSpec
from tempergraph.executors import capabilities
from tempergraph.executors.capabilities import DECLARED
from tempergraph.model import prompt_lint
from tempergraph.model.prompt_lint import LintFinding, lint, names

from .conftest import DOCS
from .fixtures.workflows import crit, draft_check, named

RULE = "prompt-lint:lint-tool-name-foreign"
SPEC = DOCS / "specs" / "prompt-audit.spec.md"


def draft(template: str, executor: str) -> WorkflowSpec:
    step = Step(prompt=template, tools=["read", "write"], produces={"notes": "file"}, executor=executor,
                gate=Gate(check=draft_check, criteria=[crit("c-file")]))
    return named(Workflow(order=["draft"], units={"draft": step}, issue_repository="acme/notes",
                          routing=Routing(description="Write notes")))


def foreign(template: str, executor: str) -> list[LintFinding]:
    return [f for f in lint(draft(template, executor)) if f.code == "lint-tool-name-foreign"]


def named_in(finding: LintFinding) -> str:
    return re.match(r"`([^`]+)`", finding.message).group(1)  # type: ignore[union-attr]


def by_name(found: list[LintFinding]) -> dict[str, str]:
    return {named_in(f): f.message for f in found}


def holders(message: str) -> set[str]:
    return set(re.match(r"`[^`]+` is a tool name of (.*?), not of", message).group(1).split(", "))  # type: ignore[union-attr]


TEMPLATE = "Write the notes for {request}: read with `view_file` or `read_file`, search with `Grep`."

EXPECTED: dict[str, dict[str, set[str]]] = {
    "antigravity": {"Grep": {"claude", "agent-sdk"}},
    "claude": {"view_file": {"antigravity"}, "read_file": {"messages-api"}},
    "agent-sdk": {"view_file": {"antigravity"}, "read_file": {"messages-api"}},
    "messages-api": {"view_file": {"antigravity"}, "Grep": {"claude", "agent-sdk"}},
}


@pytest.mark.parametrize("executor", sorted(DECLARED))
def test_ac1_pra_ac10_both_sets_of_names_are_known(executor: str) -> None:
    """AC 1, AC 3, PRA-AC10: a list name and a step name pass on `antigravity`; `claude` keeps its findings."""
    found = by_name(foreign(TEMPLATE, executor))
    assert {n: holders(m) for n, m in found.items()} == EXPECTED[executor]
    assert len(foreign(TEMPLATE, executor)) == len(EXPECTED[executor])
    if executor == "claude":
        assert found["view_file"] == ("`view_file` is a tool name of antigravity, not of this step's executor; "
                                      "name the capability instead")


def test_ac3_pra_ac10_the_name_reader_returns_what_it_returned() -> None:
    """AC 3: the shared reader finds tool names of tool maps only, so a never-granted name is not one."""
    assert names("`view_file`, `read_file`, `Grep`, `run_workflow`").tools == ("view_file", "read_file", "Grep")


@pytest.mark.parametrize("executor", sorted(DECLARED))
def test_ac1_pra_ac10_the_audit_renders_each_name_once(tmp_path: Path, executor: str) -> None:
    """AC 1, PRA-B4: `audit` renders the lint's finding once for each name."""
    ctx = AuditContext(target=tmp_path, caps={"claude": DECLARED["claude"]}, probe=lambda name: "2.1.329",
                       which=lambda prog: f"/usr/bin/{prog}", plugin_cache=tmp_path / "no-cache")
    rep = audit(draft(TEMPLATE, executor), {"definition"}, ctx)
    shown = [f.statement for f in rep.findings if f.rule == RULE]
    assert sorted(re.match(r"`([^`]+)`", s).group(1) for s in shown) == sorted(EXPECTED[executor])  # type: ignore[union-attr]
    assert not [f for f in rep.findings if f.rule == "tool-name-unknown"]


def test_ac4_pra_ac11_the_declaration_alone_decides(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC 4, PRA-AC11: replacing the declaration changes what the rule accepts, with no change to the lint."""
    pairs = capabilities.ANTIGRAVITY_TOOL_PAIRS
    without = tuple(p for p in pairs if p[1] != "read_file")
    monkeypatch.setattr(capabilities, "ANTIGRAVITY_TOOL_PAIRS", without)
    assert "read_file" in by_name(foreign("Read with `read_file`.", "antigravity"))
    monkeypatch.setattr(capabilities, "ANTIGRAVITY_TOOL_PAIRS", pairs)
    assert foreign("Read with `read_file`.", "antigravity") == []
    # a step name a test adds to a pair is accepted: `search_files` is a name of another executor's map
    assert "search_files" in by_name(foreign("Search with `search_files`.", "antigravity"))
    monkeypatch.setattr(capabilities, "ANTIGRAVITY_TOOL_PAIRS", (*pairs, ("grep_search", "search_files")))
    assert foreign("Search with `search_files`.", "antigravity") == []

    never = dict(capabilities.ANTIGRAVITY_NEVER_GRANTED)
    assert "runs arbitrary Python" in by_name(foreign("Run `run_workflow`.", "antigravity"))["run_workflow"]
    monkeypatch.setattr(capabilities, "ANTIGRAVITY_NEVER_GRANTED", {k: v for k, v in never.items()
                                                                    if k != "run_workflow"})
    assert foreign("Run `run_workflow`.", "antigravity") == []
    monkeypatch.setattr(capabilities, "ANTIGRAVITY_NEVER_GRANTED", never)
    assert "run_workflow" in by_name(foreign("Run `run_workflow`.", "antigravity"))


def test_ac4_the_lint_holds_no_list_of_tool_names() -> None:
    """AC 4: the lint source names none of the tools the declaration holds."""
    source = Path(prompt_lint.__file__).read_text(encoding="utf-8")
    for literal in ("read_file", "write_file", "run_workflow", "browser_"):
        assert literal not in source, literal


def test_ac2_pra_ac12_a_never_granted_tool_is_reported_with_its_reason() -> None:
    """AC 2, AC 3, PRA-AC12: reported on `antigravity` with the declared reason, never on `claude`."""
    found = by_name(foreign("Run `run_workflow`, again `run_workflow`, then `browser_open`.", "antigravity"))
    assert set(found) == {"run_workflow", "browser_open"}
    assert len(foreign("Run `run_workflow`, again `run_workflow`.", "antigravity")) == 1
    assert "runs arbitrary Python" in found["run_workflow"]
    assert capabilities.ANTIGRAVITY_NEVER_GRANTED["browser_*"] in found["browser_open"]
    assert foreign("Run `run_workflow`, then `browser_open`.", "claude") == []


def test_ac2_pra_ac12_the_audit_shows_a_never_granted_tool_with_its_reason(tmp_path: Path) -> None:
    """AC 2, PRA-AC12: `audit` shows `run_workflow` and `browser_open` once each, with the declared reason."""
    ctx = AuditContext(target=tmp_path, caps={"claude": DECLARED["claude"]}, probe=lambda name: "2.1.329",
                       which=lambda prog: f"/usr/bin/{prog}", plugin_cache=tmp_path / "no-cache")
    template = "Run `run_workflow`, again `run_workflow`, then `browser_open`, for {request}."
    shown = {re.match(r"`([^`]+)`", f.statement).group(1): f.statement  # type: ignore[union-attr]
             for f in audit(draft(template, "antigravity"), {"definition"}, ctx).findings if f.rule == RULE}
    assert set(shown) == {"run_workflow", "browser_open"}
    assert "runs arbitrary Python" in shown["run_workflow"]
    assert capabilities.ANTIGRAVITY_NEVER_GRANTED["browser_*"] in shown["browser_open"]
    claude = audit(draft(template, "claude"), {"definition"}, ctx).findings
    assert [f for f in claude if f.rule == RULE] == []


def test_ac2_pra_ac12_a_name_never_granted_is_reported_for_that_reason_only(monkeypatch: pytest.MonkeyPatch) -> None:
    """AC 2, PRA-AC12: a name that a pair holds and the declaration never grants gets the never-granted finding."""
    monkeypatch.setattr(capabilities, "ANTIGRAVITY_NEVER_GRANTED", {"read_file": "reads outside the step"})
    found = foreign("Read with `read_file`.", "antigravity")
    assert len(found) == 1 and "reads outside the step" in found[0].message
    assert "never grants" in found[0].message


@pytest.mark.parametrize("executor", sorted(DECLARED))
def test_ac1_pra_ac13_a_name_no_executor_holds_is_not_flagged(executor: str) -> None:
    """AC 1, PRA-AC13: `notes` is in no executor's tool map."""
    assert foreign("Write `notes` for {request}.", executor) == []


def _defined(text: str, ident: str) -> list[str]:
    return re.findall(rf"^(?:### {ident}\b|- {ident} \().*$", text, re.M)


def test_ac5_spec_states_both_sets() -> None:
    """AC 5: PRA-B15 and PRA-B16 each have scenarios and a bounded sentence; PRA-AC10 to PRA-AC13 name them."""
    specs = "\n".join(p.read_text(encoding="utf-8") for p in sorted((DOCS / "specs").glob("*.spec.md")))
    text = SPEC.read_text(encoding="utf-8")
    for b in ("PRA-B15", "PRA-B16"):
        assert len(_defined(specs, b)) == 1, b
        body = text.split(f"### {b} ", 1)[1].split("\n### ", 1)[0]
        sentence = re.search(r"^WHEN .* SHALL .*$", body, re.M)
        assert sentence is not None and len(sentence.group(0)) <= 500
        assert re.search(r"^- GIVEN .* WHEN .* THEN ", body, re.M)
    for n in range(10, 14):
        found = _defined(specs, f"PRA-AC{n}")
        assert len(found) == 1, n
        assert re.match(rf"- PRA-AC{n} \(([^)]*)\)", found[0]).group(1)  # type: ignore[union-attr]
        assert re.search(r"PRA-B\d+", found[0])


def test_ac6_tests_are_model_free() -> None:
    """AC 6: this file starts no model session, launches no process and pins no change note id."""
    source = Path(__file__).read_text(encoding="utf-8")
    forbidden = ("pytest.mark." + "live", "sub" + "process", "os." + "system", "E0." + "14.0-")
    assert [w for w in forbidden if w in source] == []


def test_ac7_specs_within_budget() -> None:
    """AC 7: the two specs the change touched stay within 400 lines and 30,720 bytes; LIF-B12 is defined once."""
    for name in ("prompt-audit.spec.md", "lifecycle-and-evals.spec.md"):
        data = (DOCS / "specs" / name).read_bytes()
        assert len(data) <= 30_720, name
        assert len(data.decode("utf-8").splitlines()) <= 400, name
    life = (DOCS / "specs" / "lifecycle-and-evals.spec.md").read_text(encoding="utf-8")
    assert len(re.findall(r"^### LIF-B12\b", life, re.M)) == 1
