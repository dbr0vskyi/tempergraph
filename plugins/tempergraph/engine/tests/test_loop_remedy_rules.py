"""The remedy line of a loop issue from a named rule (LRR-AC1 to LRR-AC4; task l4, AC 1 and AC 2).

Every issue is filed to a `MemoryCodeHost` as `test_loop_issues.py` does; the fixtures hold engine records only.
"""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate

from .test_filing import CANARY, finding
from .test_loop_issues import filed, section

NOT_DETERMINED = "not determined from the recorded facts"
HEAD = "## Suggested remedy"
START = {"kind": "run_started", "ts": "2026-11-25T04:00:00+00:00"}
DECLARED = {"workflow": "demo", "units": ["draft"], "criteria": ["a", "b", "c1", "c2"]}
ROW_OF = {"loop_budget_used": "Loop budget: used", "loop_budget_limit": "Loop budget: used",
          "check_failed_id": "Failed by a check", "judge_blocked_id": "Blocked by the judge",
          "command_limit_s": "given", "command_last_finished_s": "last finished run"}


def budget(used: int, limit: int) -> dict[str, Any]:
    return {"kind": "budget", "unit": "draft", "counter": "loops:draft", "used": used, "limit": limit}


def judged(*blockers: str) -> dict[str, Any]:
    return {"kind": "judgement", "unit": "draft", "blockers": list(blockers)}


def checked(*failed: str) -> dict[str, Any]:
    return {"kind": "check", "unit": "draft", "result": "FAIL", "failed": list(failed)}


def killed(*commands: dict[str, Any]) -> dict[str, Any]:
    return {"kind": "pause", "unit": "draft", "reason": "command_killed", "command_killed": list(commands)}


def command(limit: Any = 100, last: Any = 40) -> dict[str, Any]:
    return {"limit_s": limit, "elapsed_s": limit, "last_finished_s": last}


def issue(tmp_path: Path, cause: str, *records: dict[str, Any], **kw: Any) -> str:
    """The body of the issue filed for a finding of `cause` over the run `records`."""
    f = finding(cause=cause, unit="draft", **kw)  # its `failed` names a failing thing, as FFD-B17 asks
    cand = Candidate(finding=f, confidence=0.9, attributed=True, records=[START, *records], declared=DECLARED)
    host = MemoryCodeHost()
    filed(host, tmp_path, cand)
    return str(host.issues[0]["body"])


def line_of(body: str) -> str:
    return section(body, HEAD).split("\n\n", 1)[0].strip()


def budget_issue(tmp_path: Path, *blocks: tuple[str, ...]) -> str:
    return issue(tmp_path, "loop_budget_spent", budget(1, 1), *(judged(*b) for b in blocks))


def rule_issue(tmp_path: Path, which: str) -> str:
    if which == "budget":
        return budget_issue(tmp_path, ("c1",), ("c2",))
    if which == "retry":
        return issue(tmp_path, "retries_spent", checked("a"), judged("b"))
    return issue(tmp_path, "step_timeout", killed(command()))


def test_three_fixtures_leave_three_rule_ids(tmp_path: Path) -> None:  # LRR-AC4; AC 2
    budget_body = rule_issue(tmp_path, "budget")
    retry_body = rule_issue(tmp_path, "retry")
    env_body = rule_issue(tmp_path, "environment")
    lines = [line_of(b) for b in (budget_body, retry_body, env_body)]
    assert lines[0].startswith("`loop_budget_blockers_differ`")
    assert lines[1].startswith("`retry_accounting_ids_differ`")
    assert lines[2].startswith("`command_limit_environment`")
    assert len(set(lines)) == 3
    run = section(budget_body, "## Run")  # the report shows the used count, the limit and both blockers
    assert "used `1` of `1`" in run and "`c1`" in run and "`c2`" in run
    run = section(retry_body, "## Run")
    assert "Failed by a check: `a`" in run and "Blocked by the judge: `b`" in run
    run = section(env_body, "## Run")
    assert "`100`" in run and "`40`" in run


@pytest.mark.parametrize("twin", ["same blocker", "id in both", "longer run", "one never finished", "over 20 commands"])
def test_the_twins_of_the_three_fixtures_are_not_determined(tmp_path: Path, twin: str) -> None:  # LRR-AC4; AC 2
    if twin == "same blocker":
        body = budget_issue(tmp_path, ("c1",), ("c1",))
    elif twin == "id in both":
        body = issue(tmp_path, "retries_spent", checked("a"), judged("a", "b"))
    elif twin == "longer run":
        body = issue(tmp_path, "step_timeout", killed(command(100, 130)))
    elif twin == "one never finished":
        body = issue(tmp_path, "step_timeout", killed(command(100, 40), command(100, None)))
    else:
        body = issue(tmp_path, "step_timeout", killed(*[command(100, 40) for _ in range(21)]))
    assert line_of(body) == NOT_DETERMINED


def test_a_rule_line_holds_the_id_fixed_words_and_field_names(tmp_path: Path) -> None:  # LRR-AC1; AC 1
    for which, rule_id, fields in (("budget", "loop_budget_blockers_differ",
                                    ["loop_budget_used", "loop_budget_limit", "judge_blocked_id"]),
                                   ("retry", "retry_accounting_ids_differ", ["check_failed_id", "judge_blocked_id"]),
                                   ("environment", "command_limit_environment",
                                    ["command_limit_s", "command_last_finished_s"])):
        text = section(rule_issue(tmp_path, which), HEAD)
        got = text.split("\n\n", 1)[0].strip()
        m = re.fullmatch(r"`(\w+)`: ([^`]+?) \(reads ((?:`\w+`(?:, )?)+)\)", got)
        assert m, got
        assert m.group(1) == rule_id and 0 < len(m.group(2).split()) <= 12
        assert re.findall(r"`(\w+)`", m.group(3)) == fields


def test_no_facts_and_a_cause_no_rule_mentions_leave_only_the_second_form(tmp_path: Path) -> None:  # LRR-AC1; AC 1
    body = issue(tmp_path, "retry_burst")
    assert section(body, HEAD).startswith(NOT_DETERMINED) and line_of(body) == NOT_DETERMINED
    exit_record = {"kind": "run_exit", "exit_code": 1, "reason": "failed"}
    body = issue(tmp_path, "step_timeout", exit_record)
    assert line_of(body) == NOT_DETERMINED
    assert "Three or more retries" not in body  # the cause's drafted sentence is no longer printed


def test_a_canary_of_the_request_the_judge_and_an_analysis_is_in_no_word_of_the_line(tmp_path: Path) -> None:
    # LRR-AC1; AC 1
    noise = [{"kind": "judgement", "unit": "draft", "blockers": ["c1"], "note": CANARY, "reason": CANARY},
             {"kind": "judgement", "unit": "draft", "blockers": ["c2"], "note": CANARY},
             {"kind": "analysis", "unit": "draft", "sentence": CANARY, "candidate_change": CANARY}]
    for which in ("budget", "none"):
        cause = "loop_budget_spent" if which == "budget" else "retry_burst"
        body = issue(tmp_path, cause, budget(1, 1), *noise, request=CANARY, note=CANARY)
        assert CANARY not in section(body, HEAD) and CANARY not in body
        assert line_of(body).startswith("`loop_budget_blockers_differ`" if which == "budget" else NOT_DETERMINED)


def test_two_retries_spent_findings_with_different_facts_leave_different_lines(tmp_path: Path) -> None:
    # LRR-AC2; AC 1
    same = issue(tmp_path, "retries_spent", checked("a"), judged("b"))
    other = issue(tmp_path, "retries_spent", checked("a"), judged("a", "b"))
    assert line_of(same).startswith("`retry_accounting_ids_differ`") and line_of(other) == NOT_DETERMINED
    assert line_of(same) != line_of(other)


def test_a_fact_that_reads_not_recorded_keeps_a_rule_from_holding(tmp_path: Path) -> None:  # LRR-AC2; AC 1
    none_finished = issue(tmp_path, "step_timeout", killed(command(100, None)))
    assert "last finished run not recorded" in section(none_finished, "## Run")
    assert line_of(none_finished) == NOT_DETERMINED
    no_id = issue(tmp_path, "retries_spent", checked(), judged("b"))
    assert line_of(no_id) == NOT_DETERMINED
    no_judgement = issue(tmp_path, "retries_spent", checked("a"))
    assert line_of(no_judgement) == NOT_DETERMINED and "Blocked by the judge: not recorded" in section(no_judgement, "## Run")
    no_budget = issue(tmp_path, "loop_budget_spent", judged("c1"), judged("c2"))
    assert line_of(no_budget) == NOT_DETERMINED and "Loop budget: not recorded" in section(no_budget, "## Run")


COST_FIGURES: dict[str, tuple[str, dict[str, float]]] = {  # cause -> (the rule id, the figures the lens records)
    "cost_repeat_share": ("cost_repeat_share_figure", {"share": 0.4, "monthly_saving_usd": 12.5}),
    "cost_retry_after_check": ("cost_retry_after_check_figure", {"monthly_saving_usd": 8.0}),
    "cost_judge_over_step": ("cost_judge_over_step_figure", {"monthly_saving_usd": 9.0}),
    "cost_expensive_unblocked": ("cost_expensive_unblocked_figure", {"monthly_saving_usd": 30.0}),
    "cost_recurring_blocker:c1": ("cost_recurring_blocker_figure", {"runs": 4, "monthly_saving_usd": 6.0}),
    "cost_first_attempt_share": ("cost_first_attempt_share_figure", {"share": 0.7, "usd_per_run": 1.25}),
    "cost_quiet_judge": ("cost_quiet_judge_figure", {"verdicts": 12, "pass_rate": 0.95, "judge_usd": 3.0,
                                                    "judge_share": 0.6, "monthly_usd": 20.0}),
    "cost_first_try_check_fail": ("cost_first_try_check_fail_figure", {"visits": 9, "share": 0.8}),
    "route_rare_arm:a": ("route_rare_arm_share", {"share": 0.05, "runs": 40, "arm_runs": 2}),
}


def cost_issue(tmp_path: Path, cause: str, figures: dict[str, Any]) -> str:
    return issue(tmp_path, cause, figures=figures, lens="cost")


@pytest.mark.parametrize("cause", list(COST_FIGURES))
def test_a_cost_cause_names_its_own_rule_with_the_three_cautions(tmp_path: Path, cause: str) -> None:
    # LRR-AC5; AC 2
    rule_id, figures = COST_FIGURES[cause]
    body = cost_issue(tmp_path, cause, figures)
    got = line_of(body)
    m = re.fullmatch(r"`(\w+)`: ([^`]+?) \(reads ((?:`\w+`(?:, )?)+)\)", got)
    assert m, got
    assert m.group(1) == rule_id and 0 < len(m.group(2).split()) <= 12
    words = m.group(2).lower()
    assert "may be right" in words and "measure" in words and "do not remove" in words
    assert sorted(re.findall(r"`(\w+)`", m.group(3))) == sorted(figures)  # the figures it reads are shown as figures
    evidence = section(body, "## Evidence")
    for name, value in figures.items():
        assert f"`{name}` {value}" in evidence


@pytest.mark.parametrize("cause", list(COST_FIGURES))
def test_a_cost_cause_with_a_figure_missing_or_not_a_number_is_not_determined(tmp_path: Path, cause: str) -> None:
    # LRR-AC5; AC 2
    _, figures = COST_FIGURES[cause]
    name = sorted(figures)[0]
    missing = {k: v for k, v in figures.items() if k != name}
    assert line_of(cost_issue(tmp_path, cause, missing)) == NOT_DETERMINED
    assert line_of(cost_issue(tmp_path, cause, {**figures, name: "many"})) == NOT_DETERMINED
    assert line_of(cost_issue(tmp_path, cause, {})) == NOT_DETERMINED


def test_a_designed_cost_cause_has_no_rule_and_every_cost_fault_has_one() -> None:  # LRR-AC5, LRR-B9; AC 2
    from tempergraph.improve import causes, remedy_rules

    for cause in ("cost_unpriced_gate", "cost_cap"):
        assert causes.CAUSES[cause].klass == "designed"
        assert remedy_rules.choose(cause, {"figures": {"sessions": 3, "share": 0.5}}, None) is None
    for code, c in causes.CAUSES.items():
        if c.klass == "fault" and (code.startswith("cost_") or code == "route_rare_arm"):
            fixture = next(k for k in COST_FIGURES if k.split(":")[0] == code)  # a fixture exists for the cause
            assert remedy_rules.choose(fixture, {"figures": COST_FIGURES[fixture][1]}, None) is not None, code


@pytest.mark.parametrize("which", ["budget", "retry", "environment"])
def test_every_field_the_line_lists_is_in_the_same_issue_with_the_value_read(tmp_path: Path, which: str) -> None:
    # LRR-AC2, LRR-AC3; AC 1
    body = rule_issue(tmp_path, which)
    fields = re.findall(r"`(\w+)`", line_of(body).split("(reads", 1)[1])
    assert fields
    run = section(body, "## Run")
    for name in fields:
        assert ROW_OF[name] in run, name
    values = {"budget": ["`1`", "`c1`", "`c2`"], "retry": ["`a`", "`b`"], "environment": ["`100`", "`40`"]}[which]
    for v in values:
        assert v in run
