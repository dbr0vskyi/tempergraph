"""The cost lens in the loop child and its rules over the last runs of a version (LCR-B1 to LCR-B7)."""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import child, lenses, loop_report, params
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import read_findings
from tempergraph.store.layout import run_dir, state_root_path

from .fixtures.workflows import crit, two_step
from .test_run import go, judge, records, registry

RULE_PARAMS = ("cost.recent_runs", "cost.first_attempt_share", "cost.first_attempt_min_usd", "cost.min_verdicts",
               "cost.quiet_judge_pass_rate", "cost.quiet_judge_share", "cost.min_visits", "cost.first_try_fail_share")


def step(cost: float, sid: str = "s-draft") -> Any:
    return answer("Wrote notes.md\nARTIFACT notes: notes.md", session_id=sid, cost=cost)


def review_step(cost: float = 0.01) -> Any:
    return answer("Looks fine\nARTIFACT verdict: ok", session_id="s-review", cost=cost)


def runs(repo: Path, n: int, steps: Callable[[], list[Any]], judges: Callable[[], list[Any]], spec: Any = None,
         prefix: str = "C") -> list[str]:
    """`n` fixture runs of one version, each finished; returns their task ids."""
    tasks = []
    for i in range(n):
        task = f"{prefix}-{i}"
        out = go(repo, standin("claude", steps=steps(), judges=judges()), spec, task=task)
        assert out.exit_code is ExitCode.FINISHED, out.message
        tasks.append(task)
    return tasks


def cheap_judges(cost: float = 0.01) -> Callable[[], list[Any]]:
    return lambda: [answer(judge().text, tools=("Read",), session_id="j", cost=cost) for _ in range(2)]


def rules_of(repo: Path) -> dict[tuple[str, str], dict[str, Any]]:
    spec = two_step()
    got = lenses.cost_findings(state_root_path(repo), spec.name, spec.version)
    return {(f["rule"], f["unit"]): f for f in got["findings"]}


def test_lcr_ac2_a_unit_whose_first_attempts_are_a_large_share_is_a_finding(repo: Path) -> None:  # LCR-AC2 (LCR-B2)
    runs(repo, 10, lambda: [step(2.0), review_step()], cheap_judges())
    got = lenses.cost_findings(state_root_path(repo), "demo", "0.1.0")
    assert got["first_attempt"]["draft"] > 0.9 and "review" in got["first_attempt"]  # every unit's share is reported
    f = rules_of(repo)[("first_attempt_share", "draft")]
    assert f["filed"] is True and f["runs"] == 10 and f["usd_per_run"] == 2.0
    assert ("first_attempt_share", "review") not in rules_of(repo)


def test_lcr_ac2_an_even_spread_or_a_cheap_unit_is_no_filed_finding(repo: Path, tmp_path: Path) -> None:
    # LCR-AC2 (LCR-B2)
    runs(repo, 10, lambda: [step(0.01), review_step()], cheap_judges())
    assert not [k for k in rules_of(repo) if k[0] == "first_attempt_share"]  # a share of 1 in 4 is under 0.3
    other = tmp_path / "other"
    other.mkdir()
    import subprocess

    for a in (["init", "-q", "-b", "main"], ["config", "user.email", "t@e.invalid"], ["config", "user.name", "T"]):
        subprocess.run(["git", *a], cwd=other, check=True)
    (other / "README").write_text("x")
    subprocess.run(["git", "add", "."], cwd=other, check=True)
    subprocess.run(["git", "commit", "-qm", "init"], cwd=other, check=True)
    runs(other, 10, lambda: [step(0.5), review_step()], cheap_judges())  # a large share under the floor of 1 USD
    f = rules_of(other)[("first_attempt_share", "draft")]
    assert f["filed"] is False


def test_lcr_ac3_a_judge_that_passes_nearly_always_at_a_large_share_is_a_finding(repo: Path) -> None:
    # LCR-AC3 (LCR-B3)
    runs(repo, 10, lambda: [step(0.1), review_step(0.1)], cheap_judges(1.0))
    f = rules_of(repo)[("quiet_judge", "draft")]
    assert f["verdicts"] == 10 and f["pass_rate"] == 1.0 and f["judge_share"] == 10.0 and f["judge_usd"] == 10.0
    assert f["filed"] is True  # 10 USD of judge sessions in the window meets the filing floor
    remedy = lenses.causemod.cause_of("cost_quiet_judge").remedy
    assert "may be right to pass" in remedy and "measure" in remedy and "not remove" in remedy


def test_lcr_ac3_a_cheap_judge_or_one_that_blocks_is_no_finding(repo: Path) -> None:  # LCR-AC3 (LCR-B3)
    runs(repo, 10, lambda: [step(0.1), review_step(0.1)], cheap_judges(0.01))  # a judge at a tenth of its step
    assert not [k for k in rules_of(repo) if k[0] == "quiet_judge"]
    from .test_run import verdict_block

    texts = [verdict_block("UNMET"), verdict_block("MET"), verdict_block("MET")]  # the draft's first verdict blocks
    runs(repo, 10, lambda: [step(0.1), step(0.1), review_step(0.1)],
         lambda: [answer(x, tools=("Read",), session_id=f"j{i}", cost=1.0) for i, x in enumerate(texts)], prefix="B")
    got = rules_of(repo)
    assert ("quiet_judge", "draft") not in got  # half of its verdicts block: no finding for it
    assert ("quiet_judge", "review") in got


def first_try_fails(ctx: Any) -> Any:
    """A check that fails at the first attempt of a visit and passes at the next."""
    from tempergraph.api import CheckResult
    from tempergraph.contracts import CheckFinding

    if int(getattr(ctx, "attempt", 1)) == 1:
        return CheckResult(result="FAIL", evidence="first try",
                           findings=[CheckFinding(status="fail", criterion="c-file", place="notes.md", fix="fix")])
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="c-file")])


def flaky_check() -> Any:
    from tempergraph.api import callable_ref

    return callable_ref(first_try_fails)


def flaky_spec() -> Any:
    import dataclasses

    spec = two_step()
    d = spec.units["draft"]
    gate = dataclasses.replace(d.gate, check=flaky_check(), criteria=(crit("c-file"),))
    return dataclasses.replace(spec, units={**spec.units, "draft": dataclasses.replace(d, gate=gate)})


def test_lcr_ac4_a_check_that_fails_first_in_most_visits_files_under_the_floor(repo: Path) -> None:
    # LCR-AC4 (LCR-B4)
    spec = flaky_spec()
    runs(repo, 10, lambda: [step(0.01), step(0.01), review_step()], cheap_judges(), spec=spec)
    f = rules_of(repo)[("first_try_check_fail", "draft")]
    assert f["visits"] == 10 and f["share"] == 1.0 and f["filed"] is True  # the retries cost 0.1 USD in all
    assert ("first_try_check_fail", "review") not in rules_of(repo)


def test_lcr_ac4_fewer_visits_than_the_minimum_make_no_finding(repo: Path) -> None:  # LCR-AC4 (LCR-B4)
    spec = flaky_spec()
    runs(repo, 9, lambda: [step(0.01), step(0.01), review_step()], cheap_judges(), spec=spec)
    assert not [k for k in rules_of(repo) if k[0] == "first_try_check_fail"]


def test_lcr_ac5_each_rule_has_parameters_with_no_data_yet() -> None:  # LCR-AC5 (LCR-B2, LCR-B3, LCR-B4), IMD-AC3
    for name in RULE_PARAMS:
        p = params.PARAMS[name]
        assert p.provenance == "default_no_data" and p.source.startswith("LCR-B"), name
    assert params.value("cost.quiet_judge_pass_rate") == 0.9 and params.value("cost.first_try_fail_share") == 0.5
    shown = {p["name"] for p in lenses.cost_findings(Path("/nonexistent"), "demo", "0.1.0")["params"]}
    assert set(RULE_PARAMS) <= shown


def summary_of(repo: Path, task: str) -> dict[str, Any]:
    return next(r for r in reversed(records(repo, task)) if r["kind"] == "finding_recorded")


def hand(repo: Path, task: str, home: Path) -> dict[str, Any]:
    root = state_root_path(repo)
    path = child.hand_off(root, two_step(), task, f"demo/{task}", summary_of(repo, task), dry_run=False,
                          judge_executor="claude", home=home, operator_review="off")
    assert path is not None
    return dict(json.loads(path.read_text()))


def loop_rows(repo: Path, task: str, kind: str) -> list[dict[str, Any]]:
    p = run_dir(state_root_path(repo), "demo", task) / "loop.jsonl"
    return [r for r in map(json.loads, p.read_text().splitlines()) if r["kind"] == kind]


def test_lcr_ac1_the_tenth_exit_files_the_cost_findings_through_the_loop(repo: Path, tmp_path: Path) -> None:
    # LCR-AC1 (LCR-B1, LCR-B5, LCR-B6), LCR-AC6 (LCR-B7)
    tasks = runs(repo, 10, lambda: [step(2.0), review_step()], cheap_judges())
    assert [summary_of(repo, t)["lenses"]["cost"] for t in tasks] == [False] * 9 + [True]
    t = hand(repo, tasks[-1], tmp_path / "home")
    assert t["lenses"]["cost"] is True and t["watch_only"] is False
    host = MemoryCodeHost()
    out = child.process(t, registry(standin("claude")), host)
    (lens,) = loop_rows(repo, tasks[-1], "loop_lens")
    assert lens["lens"] == "cost" and lens["runs"] == 10 and lens["findings"]["first_attempt_share"] == 1
    lines = [f for f in read_findings(state_root_path(repo), "demo", tasks[-1]) if f.get("lens") == "cost"]
    first = next(f for f in lines if f["cause"] == "cost_first_attempt_share")
    assert first["unit"] == "draft" and first["class"] == "fault" and first["files"] is True
    assert first["figures"]["share"] > 0.9 and first["figures"]["usd_per_run"] == 2.0
    (issue,) = [i for i in host.issues if "cost_first_attempt_share" in i["title"]]
    assert issue["repo"] == "acme/notes" and "`share`" in issue["body"] and "`usd_per_run` 2.0" in issue["body"]
    assert "measure a cheaper model" in first["remedy"]  # the finding's own record
    # LRR-B1, LRR-B8: the cost rule of the cause names the remedy, with its figures; the finding's own words are not shown
    assert "`cost_first_attempt_share_figure`" in issue["body"] and "measure a cheaper model" not in issue["body"]
    assert "(reads `share`, `usd_per_run`)" in issue["body"]
    filed = [r for r in out["results"] if r["op"] == "filed"]
    assert {r["fingerprint"] for r in filed} >= {first["fingerprint"]}
    held = [r for r in out["results"] if r["op"] == "recorded"]
    assert all(r.get("reason") in ("below_floor", "designed") for r in held)
    summary = loop_rows(repo, tasks[-1], "loop_summary")[-1]  # LCR-AC6: the summary lists the rule's finding
    assert {"rule": "first_attempt_share", "unit": "draft", "op": "filed"} in summary["rules"]
    # the next turn of the lens sees the cause again: a comment on the same issue, no second issue
    t2 = {**hand(repo, tasks[-1], tmp_path / "home"), "ticket_id": "again"}
    child.process(t2, registry(standin("claude")), host)
    assert len([i for i in host.issues if "cost_first_attempt_share" in i["title"]]) == 1
    assert any(c["number"] == issue["number"] for c in host.comments)
    doc = loop_report.report(state_root_path(repo), ["demo"], None)  # LCR-AC6: `report --loop` lists it
    (row,) = [r for r in doc["workflows"][0]["rules"] if r["rule"] == "first_attempt_share"]
    assert row["unit"] == "draft" and row["files"] is True and row["figures"]["usd_per_run"] == 2.0
    assert "rule first_attempt_share draft:" in loop_report.text(doc)


def test_lcr_ac1_an_exit_that_is_not_the_lens_turn_writes_no_cost_ticket(repo: Path, tmp_path: Path) -> None:
    # LCR-AC1 (LCR-B1)
    tasks = runs(repo, 3, lambda: [step(2.0), review_step()], cheap_judges())
    root = state_root_path(repo)
    assert child.hand_off(root, two_step(), tasks[-1], f"demo/{tasks[-1]}", summary_of(repo, tasks[-1]),
                          dry_run=False, judge_executor="claude", home=tmp_path / "home", operator_review="off") is None


@pytest.mark.parametrize("filing", ["dry_run", "record"])
def test_lcr_ac1_a_dry_run_or_a_hold_sends_nothing(repo: Path, tmp_path: Path, filing: str) -> None:
    # LCR-AC1 (LCR-B6)
    tasks = runs(repo, 10, lambda: [step(2.0), review_step()], cheap_judges())
    t = hand(repo, tasks[-1], tmp_path / "home")
    t = {**t, "dry_run": True} if filing == "dry_run" else {**t, "autonomy": "record"}
    host = MemoryCodeHost()
    child.process(t, registry(standin("claude")), host)
    assert host.issues == [] and host.comments == []

