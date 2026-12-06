"""Tests of the run statistics aggregate (spec RSA-B1 to RSA-B20).

The counting tests are ported from `site/tests/test_run_stats.py` (its counting block)
and keep their criterion ids in their names or comments. Fixtures are built by
`fixtures/published_rows.py`; each test that is ported to the engine also carries
`AC 2` of the task ss4.
"""

from __future__ import annotations

import io
import json
import time
from pathlib import Path
from typing import Any

import pytest

from tempergraph.cli.main import main
from tempergraph.observe.published_rows import load
from tempergraph.observe.run_aggregate import build, render
from tempergraph.observe.supervision_report import aggregate as supervision_aggregate

from .fixtures.published_rows import COMMIT, answer, at, counter, fixture_rows, make_row, write_rows

EXPECTED_FILE = Path(__file__).parent / "fixtures" / "published_rows_expected.json"


def build_doc(tmp_path: Path, rows: list[dict[str, Any]], commit: str | None = None) -> dict[str, Any]:
    loaded = load(write_rows(tmp_path / "rows.jsonl", rows))
    assert not loaded.problems, loaded.problems
    doc: dict[str, Any] = build(loaded, commit)
    return doc


def figure(fig: dict[str, Any]) -> tuple[int, int]:
    return fig["count"], fig["denominator"]


def day(n: int) -> str:
    return f"2026-01-{n:02d}T00:00:00.000Z"


def window_rows(count: int) -> list[dict[str, Any]]:
    return [make_row("m1", f"wf/r{n:02d}", 0, started_at=day(n), ended_at=day(n)) for n in range(1, count + 1)]


def answering_rows() -> list[dict[str, Any]]:
    """Run A has four answers (c1 twice, c2 twice); run B has one (c1); run C none."""
    kinds = [("c1", "proceed", "a"), ("c1", "retry", "a"), ("c2", "proceed", "b"), ("c2", "proceed", "b")]
    rows = [make_row(thread="wf/A", segment=0, exit_code=3, ended_at=at(8))]
    for n, (cause, decision, unit) in enumerate(kinds, start=1):
        rows.append(
            make_row(thread="wf/A", segment=n, ended_at=at(8, n), exit_code=3 if n < 4 else 0,
                     answered=answer(cause, decision, unit))
        )
    rows += [
        make_row(thread="wf/B", segment=0, exit_code=3),
        make_row(thread="wf/B", segment=1, ended_at=at(11), answered=answer("c1", "proceed", "a")),
        make_row(thread="wf/C", segment=0),
    ]
    return rows


# RSA-AC3 (and AC 2): a run is one machine and thread id, counted under its first segment's versions
def test_rsa_ac3_ac2_runs_and_first_segment_versions(tmp_path: Path) -> None:
    doc = build_doc(tmp_path, fixture_rows())
    groups = doc["groups"]
    # one thread id on two machines is two runs: five runs, not four
    assert groups["all_runs"]["runs"] == 5
    # R1's second and third segments ran on e2/w2, yet it counts under e1/w1 only
    assert groups["engine_versions"]["e1"]["runs"] == 4
    assert groups["engine_versions"]["e2"]["runs"] == 1
    assert groups["workflow_versions"]["w1"]["runs"] == 4
    assert groups["workflow_versions"]["w2"]["runs"] == 1
    assert sorted(groups["engine_versions"]) == ["e1", "e2"]
    assert sum(g["runs"] for g in groups["engine_versions"].values()) == groups["all_runs"]["runs"]
    # R1's answers, friction and cost are in e1 and in no figure of e2
    assert groups["engine_versions"]["e2"]["answers"]["answers_total"] == 1
    assert groups["engine_versions"]["e2"]["friction"] == {}


# RSA-AC3 (and AC 2): the versions of a run are those of the lowest segment its rows give
def test_rsa_ac3_ac2_run_whose_rows_start_at_segment_2_takes_that_segments_versions(
    tmp_path: Path,
) -> None:
    rows = [
        make_row(segment=2, engine_version="e7", workflow_version="w7"),
        make_row(segment=3, engine_version="e8", workflow_version="w8"),
    ]
    groups = build_doc(tmp_path, rows)["groups"]
    assert sorted(groups["engine_versions"]) == ["e7"]
    assert sorted(groups["workflow_versions"]) == ["w7"]


# RSA-AC4 (and AC 2): a counter takes the largest value, a figure of one segment is summed
def test_rsa_ac4_ac2_largest_counter_and_summed_running_time(tmp_path: Path) -> None:
    rows = [
        make_row(segment=0, exit_code=3, budgets=[counter("a", "retries", 1)], wall_s=10.0),
        make_row(segment=1, ended_at=at(11), budgets=[counter("a", "retries", 3)], wall_s=20.0),
    ]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert group["friction"]["a"]["retries"] == {"runs": 1, "denominator": 1, "events": 3}
    assert group["running_time_s"]["mean"] == 30.0
    assert group["running_time_s"]["median"] == 30.0


# RSA-AC4 (and AC 2): a later row that gives no counter does not reset the largest value
def test_rsa_ac4_ac2_counter_a_later_row_does_not_give_keeps_its_value(tmp_path: Path) -> None:
    rows = [
        make_row(segment=0, exit_code=3, budgets=[counter("a", "retries", 2)]),
        make_row(segment=1, ended_at=at(11)),
    ]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert group["friction"]["a"]["retries"] == {"runs": 1, "denominator": 1, "events": 2}


# RSA-AC5 (and AC 2): the last-20 window is ordered by the start of each run's first segment
def test_rsa_ac5_ac2_window_of_25_runs_holds_the_20_latest(tmp_path: Path) -> None:
    group = build_doc(tmp_path, window_rows(25))["groups"]["last_20_runs"]
    assert group["runs"] == 20
    assert group["segments"] == 20
    assert group["period"] == {"start": day(6), "end": day(25)}


# RSA-AC5 (and AC 2): a window of fewer than 20 runs holds all of them
def test_rsa_ac5_ac2_window_of_12_runs_holds_all_12(tmp_path: Path) -> None:
    group = build_doc(tmp_path, window_rows(12))["groups"]["last_20_runs"]
    assert group["runs"] == 12


# RSA-AC5 (and AC 2): a run keeps the place of its first segment
def test_rsa_ac5_ac2_a_run_keeps_the_place_of_its_first_segment(tmp_path: Path) -> None:
    rows = window_rows(23)[1:]  # runs started on days 2 to 23, 22 runs
    rows += [
        make_row("m1", "wf/late", 0, started_at=day(1), ended_at=day(1), exit_code=3),
        make_row("m1", "wf/late", 1, started_at=day(28), ended_at=day(28)),
    ]
    doc = build_doc(tmp_path, rows)
    window = doc["groups"]["last_20_runs"]
    # 23 runs; the 20 latest first segments are days 4 to 23; "late" (day 1) is outside
    assert window["runs"] == 20
    assert window["period"] == {"start": day(4), "end": day(23)}
    assert doc["groups"]["all_runs"]["period"]["end"] == day(28)


# RSA-AC6 (and AC 2): every group states machines, runs, segments, period, count and denominator
def test_rsa_ac6_ac2_groups_state_machines_runs_segments_and_period(tmp_path: Path) -> None:
    groups = build_doc(tmp_path, fixture_rows())["groups"]
    all_runs = groups["all_runs"]
    assert (all_runs["machines"], all_runs["runs"], all_runs["segments"]) == (2, 5, 9)
    assert all_runs["period"] == {"start": at(9), "end": at(15)}
    assert groups["last_20_runs"]["runs"] == 5
    e1, e2 = groups["engine_versions"]["e1"], groups["engine_versions"]["e2"]
    assert (e1["machines"], e1["runs"], e1["segments"]) == (2, 4, 7)
    assert e1["period"] == {"start": at(10), "end": at(15)}
    assert (e2["machines"], e2["runs"], e2["segments"]) == (1, 1, 2)
    assert e2["period"] == {"start": at(9), "end": at(9, 30)}
    # every figure holds its count and its denominator
    assert figure(all_runs["finished_without_operator_stop"]) == (3, 5)
    assert figure(all_runs["no_operator_answer"]) == (3, 5)


# RSA-AC6 (and AC 2): a group of one segment has that segment's end time as its period
def test_rsa_ac6_ac2_group_of_one_segment_has_that_segments_end_time(tmp_path: Path) -> None:
    group = build_doc(tmp_path, [make_row(ended_at=at(8, 15))])["groups"]["all_runs"]
    assert group["period"] == {"start": at(8, 15), "end": at(8, 15)}


# RSA-AC7 (and AC 2): runs finished without an operator's stop and runs with no operator answer
def test_rsa_ac7_ac2_finished_without_stop_and_no_operator_answer(tmp_path: Path) -> None:
    # R1 finished after pauses; R2 is one segment; R3 stopped by request and resumed;
    # R4 ended with exit code 5; R5 was resumed by the engine itself
    group = build_doc(tmp_path, fixture_rows())["groups"]["all_runs"]
    assert figure(group["finished_without_operator_stop"]) == (3, 5)  # R1, R2, R5
    assert figure(group["no_operator_answer"]) == (3, 5)  # R2, R4, R5 (engine caller)


# RSA-AC7 (and AC 2): a person's stop is an operator's stop, another stop is not
def test_rsa_ac7_ac2_person_stop_is_an_operator_stop(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/p", segment=0, exit_code=4, reason="person"),
        make_row(thread="wf/p", segment=1, ended_at=at(11)),
        make_row(thread="wf/q", segment=0, exit_code=4, reason="command_killed"),
        make_row(thread="wf/q", segment=1, ended_at=at(11)),
    ]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert figure(group["finished_without_operator_stop"]) == (1, 2)  # only wf/q


# RSA-AC8 (and AC 2): a cell counts whole runs; the answers are reported on their own
def test_rsa_ac8_ac2_answers_in_total_and_by_cause_decision_and_step(tmp_path: Path) -> None:
    answers = build_doc(tmp_path, fixture_rows())["groups"]["all_runs"]["answers"]
    # R1 has two answers (c1 and c2), R3 one (c1); the engine's re-open of R5 is none
    assert answers["answers_total"] == 3
    assert answers["answers_per_run"] == 0.6
    assert answers["by_cause"] == {
        "c1": {"count": 2, "denominator": 5, "answers": 2},
        "c2": {"count": 1, "denominator": 5, "answers": 1},
    }
    assert answers["by_decision"] == {
        "proceed": {"count": 2, "denominator": 5, "answers": 2},
        "retry": {"count": 1, "denominator": 5, "answers": 1},
    }
    assert answers["by_step"] == {
        "a": {"count": 2, "denominator": 5, "answers": 2},
        "b": {"count": 1, "denominator": 5, "answers": 1},
    }


# RSA-AC8 (and AC 2): every count is at most its denominator in every breakdown
def test_a_count_never_exceeds_its_denominator_in_any_breakdown(tmp_path: Path) -> None:
    doc = build_doc(tmp_path, answering_rows() + fixture_rows())
    cells = 0
    for group in [doc["groups"]["all_runs"], doc["groups"]["last_20_runs"],
                  *doc["groups"]["engine_versions"].values(), *doc["groups"]["workflow_versions"].values()]:
        for table in ("by_cause", "by_decision", "by_step"):
            for cell in group["answers"][table].values():
                cells += 1
                assert 0 < cell["count"] <= cell["denominator"] == group["runs"]
                assert cell["count"] <= cell["answers"]
        for steps in group["friction"].values():
            for cell in steps.values():
                assert 0 <= cell["runs"] <= cell["denominator"] <= group["runs"]
    assert cells > 10


# RSA-AC8 (and AC 2): the answers of a group add up to its total, cell by cell
def test_answers_are_reported_separately_and_add_up(tmp_path: Path) -> None:
    group = build_doc(tmp_path, answering_rows())["groups"]["all_runs"]
    answers = group["answers"]
    assert group["runs"] == 3
    assert answers["answers_total"] == 5
    assert answers["answers_per_run"] == 1.667
    assert answers["by_cause"] == {
        "c1": {"count": 2, "denominator": 3, "answers": 3},
        "c2": {"count": 1, "denominator": 3, "answers": 2},
    }
    for table in ("by_cause", "by_decision", "by_step"):
        assert sum(c["answers"] for c in answers[table].values()) == answers["answers_total"]
    assert figure(group["no_operator_answer"]) == (1, 3)


# RSA-AC8 (and AC 2): a segment with no decision adds no answer
def test_rsa_ac8_ac2_segment_with_no_decision_adds_no_answer(tmp_path: Path) -> None:
    answers = build_doc(tmp_path, [make_row()])["groups"]["all_runs"]["answers"]
    assert answers["answers_total"] == 0
    assert answers["answers_per_run"] == 0.0
    assert answers["by_cause"] == {}


# RSA-AC9 (and AC 2): friction per step and kind against the runs that reached the step
def test_rsa_ac9_ac2_friction_denominator_is_the_runs_that_reached_the_step(tmp_path: Path) -> None:
    friction = build_doc(tmp_path, fixture_rows())["groups"]["all_runs"]["friction"]
    # step a: reached by R1 and R4 (2 of 5 runs); R1's counter 1 then 3 adds 3
    assert friction["a"] == {"retries": {"runs": 1, "denominator": 2, "events": 3}}
    # step b: reached by R1, R2 and R5; two kinds stay two cells and are never summed
    assert friction["b"] == {
        "loops": {"runs": 1, "denominator": 3, "events": 2},
        "retries": {"runs": 1, "denominator": 3, "events": 1},
    }


# RSA-AC9 (and AC 2): a run that did not reach a step is not in its denominator
def test_rsa_ac9_ac2_three_runs_two_reached_the_step(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/x", segment=0, exit_code=3, budgets=[counter("a", "retries", 1)]),
        make_row(thread="wf/x", segment=1, ended_at=at(11), budgets=[counter("a", "retries", 2)]),
        make_row(thread="wf/y", by_unit={"a": {}}),
        make_row(thread="wf/z"),
    ]
    friction = build_doc(tmp_path, rows)["groups"]["all_runs"]["friction"]
    assert friction == {"a": {"retries": {"runs": 1, "denominator": 2, "events": 2}}}


# RSA-AC10 (and AC 2): mean and median over the measured runs with their number and the denominator
def test_rsa_ac10_ac2_cost_and_time_over_the_measured_runs(tmp_path: Path) -> None:
    group = build_doc(tmp_path, fixture_rows())["groups"]["all_runs"]
    # costs: R1 6.0 (the republished segment counts once), R2 4.0 (reported), R3 unmeasured,
    # R4 0.0 (a measured zero), R5 4.0
    assert group["cost_usd"] == {"mean": 3.5, "median": 4.0, "measured": 4, "denominator": 5}
    # times: R1 35, R2 7, R3 7, R4 unmeasured, R5 2
    assert group["running_time_s"] == {"mean": 12.75, "median": 7.0, "measured": 4, "denominator": 5}


# RSA-AC10 (and AC 2): a group with nothing measured has a null mean and median
def test_rsa_ac10_ac2_group_with_nothing_measured_has_null_mean_and_median(tmp_path: Path) -> None:
    rows = [make_row(estimated_cost_usd=None, reported_cost_usd=None, wall_s=None)]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert group["cost_usd"] == {"mean": None, "median": None, "measured": 0, "denominator": 1}
    assert group["running_time_s"] == {"mean": None, "median": None, "measured": 0, "denominator": 1}


# RSA-AC9 (and AC 2): the friction cell and the headline figure are not shares
def test_rsa_ac9_ac2_friction_cell_and_headline_figure_shape(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/x", budgets=[counter("a", "retries", 3), counter("a", "loops:code", 1)]),
        make_row(thread="wf/y", by_unit={"a": {}}),
        make_row(thread="wf/z", budgets=[counter("b", "retries", 0)]),
    ]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert group["friction"]["a"]["retries"] == {"runs": 1, "denominator": 2, "events": 3}
    assert group["friction"]["a"]["loops:code"] == {"runs": 1, "denominator": 2, "events": 1}
    assert group["friction"]["b"]["retries"] == {"runs": 0, "denominator": 1, "events": 0}
    assert group["friction_events_per_run"] == {
        "events": 4,
        "per_run": 1.333,
        "runs": 3,
        "runs_with_events": 1,
        "kinds_summed": ["loops:code", "retries"],
    }
    # the events of the cells add up to the headline figure
    cells = [c["events"] for step in group["friction"].values() for c in step.values()]
    assert sum(cells) == group["friction_events_per_run"]["events"]


# RSA-AC5 (and AC 2): the last 20 runs are chosen by the first start, ties by thread id
def test_rsa_ac5_ac2_window_is_chosen_by_first_start_with_a_tie_by_thread_id(tmp_path: Path) -> None:
    # 19 runs start and end on days 5 to 23; two start together on day 2; one starts first
    # and ends last, so a window by end time would hold other runs
    rows = [make_row("m1", f"wf/r{n:02d}", 0, started_at=day(n), ended_at=day(n)) for n in range(5, 24)]
    rows += [
        make_row("m1", "wf/tieB", 0, started_at=day(2), ended_at=day(4)),
        make_row("m1", "wf/tieA", 0, started_at=day(2), ended_at=day(3)),
        make_row("m1", "wf/early", 0, started_at=day(1), ended_at=day(28)),  # started first, ended last
    ]
    doc = build_doc(tmp_path, rows)
    window = doc["groups"]["last_20_runs"]
    assert doc["groups"]["all_runs"]["runs"] == 22
    assert window["runs"] == 20
    # ordered by (start, thread id): early, tieA, tieB, r05 ... so early and tieA are out, tieB is in
    assert window["period"] == {"start": day(4), "end": day(23)}
    # the same rows in the other order give the same window
    again = build_doc(tmp_path / "again", list(reversed(rows)))
    assert again["groups"]["last_20_runs"] == window


# AC 2 (the field is a format word that RSA-AC16 holds to the expected file): counts_only below 10 runs
def test_ac2_counts_only_below_the_threshold(tmp_path: Path) -> None:
    for runs in (9, 10, 11):
        doc = build_doc(tmp_path / str(runs), window_rows(runs))
        counts_only = runs < 10
        assert doc["min_runs_for_rate"] == 10
        assert doc["groups"]["all_runs"]["runs"] == runs
        assert doc["groups"]["all_runs"]["counts_only"] is counts_only
        assert doc["groups"]["last_20_runs"]["counts_only"] is counts_only


# AC 2 (the field is a format word that RSA-AC16 holds to the expected file): versions in version order
def test_ac2_versions_are_listed_in_version_order(tmp_path: Path) -> None:
    rows = [
        make_row(thread=f"wf/{v}", engine_version=v, workflow_version=v)
        for v in ("0.10.0", "0.9.0", "0.2.0", "0.11.0", "0.9.0+abc")
    ]
    doc = build_doc(tmp_path, rows)
    wanted = ["0.2.0", "0.9.0", "0.9.0+abc", "0.10.0", "0.11.0"]
    assert doc["version_order"] == {"engine_versions": wanted, "workflow_versions": wanted}
    assert sorted(doc["groups"]["engine_versions"]) == sorted(wanted)


# AC 2 (the field is a format word that RSA-AC16 holds to the expected file): runs by last exit
def test_ac2_runs_are_counted_by_last_exit(tmp_path: Path) -> None:
    rows = [
        make_row(thread="wf/done"),
        make_row(thread="wf/paused", exit_code=3, reason="input"),
        make_row(thread="wf/stopped", exit_code=4, reason="person"),
        make_row(thread="wf/budget", exit_code=5, reason="budget"),
        make_row(thread="wf/re", segment=0, exit_code=3, reason="input"),
        make_row(thread="wf/re", segment=1, ended_at=at(11)),
    ]
    group = build_doc(tmp_path, rows)["groups"]["all_runs"]
    assert group["by_last_exit"] == {
        "ended_on_budget_or_failure": 1, "finished": 2, "other": 0, "paused": 1, "stopped": 1,
    }
    assert sum(group["by_last_exit"].values()) == group["runs"]


def two_workflow_rows() -> list[dict[str, Any]]:
    """Two workflows that share no step, kind of counter, cause or decision."""
    alpha = {"engine_version": "a-e1", "workflow_version": "1.0.0"}
    beta = {"engine_version": "b-e2", "workflow_version": "2.4.1"}
    return [
        make_row("m1", "alpha/t1", 0, exit_code=3, budgets=[counter("plan", "retries", 2)], **alpha),
        make_row("m1", "alpha/t1", 1, ended_at=at(11), answered=answer("ask", "proceed", "plan"), **alpha),
        make_row("m2", "beta/t1", 0, exit_code=3, budgets=[counter("check", "loops", 1)], **beta),
        make_row("m2", "beta/t1", 1, ended_at=at(11), answered=answer("gate", "abort", "ship"), **beta),
    ]


# RSA-AC13 (and AC 1, AC 2): rows of two workflows give each name its own cells and no other name
def test_rsa_ac13_ac1_ac2_rows_of_two_workflows_give_both_aggregates(tmp_path: Path) -> None:
    doc = build_doc(tmp_path, two_workflow_rows())
    groups = doc["groups"]
    assert groups["all_runs"]["runs"] == 2
    assert sorted(groups["workflow_versions"]) == ["1.0.0", "2.4.1"]
    assert sorted(groups["engine_versions"]) == ["a-e1", "b-e2"]
    # every name of the rows has a cell of its own, counted by RSA-B12 and RSA-B13
    everything = groups["all_runs"]
    assert everything["answers"]["by_cause"] == {
        "ask": {"count": 1, "denominator": 2, "answers": 1},
        "gate": {"count": 1, "denominator": 2, "answers": 1},
    }
    assert sorted(everything["answers"]["by_decision"]) == ["abort", "proceed"]
    assert sorted(everything["answers"]["by_step"]) == ["plan", "ship"]
    assert everything["friction"] == {
        "check": {"loops": {"runs": 1, "denominator": 1, "events": 1}},
        "plan": {"retries": {"runs": 1, "denominator": 1, "events": 2}},
    }
    # each workflow's own group holds its own names only
    alpha, beta = groups["workflow_versions"]["1.0.0"], groups["workflow_versions"]["2.4.1"]
    assert list(alpha["answers"]["by_cause"]) == ["ask"] and list(beta["answers"]["by_cause"]) == ["gate"]
    assert list(alpha["friction"]) == ["plan"] and list(beta["friction"]) == ["check"]
    assert list(beta["friction"]["check"]) == ["loops"]
    # no name that the rows do not give, and no workflow name
    given = {"ask", "gate", "proceed", "abort", "plan", "ship", "check", "retries", "loops"}
    names = {k for g in (everything, alpha, beta) for t in ("by_cause", "by_decision", "by_step")
             for k in g["answers"][t]}
    names |= {s for g in (everything, alpha, beta) for s, kinds in g["friction"].items() for s in (s, *kinds)}
    assert names == given
    assert everything["friction_events_per_run"]["kinds_summed"] == ["loops", "retries"]
    text = repr(doc)
    assert "alpha" not in text and "beta" not in text


# RSA-AC14 (and AC 1, AC 2): the verb writes the aggregate the build gives, to the file in a folder it
# makes and, with no --out, to standard output; the file and the text are those of `render`
def test_rsa_ac14_ac1_ac2_verb_writes_the_aggregate_to_a_file_or_to_standard_output(tmp_path: Path) -> None:
    rows = write_rows(tmp_path / "rows.jsonl", fixture_rows())
    expected = render(build(load(rows), COMMIT))
    out_file = tmp_path / "made" / "stats.json"
    out, err = io.StringIO(), io.StringIO()
    assert main(["aggregate", str(rows), "--out", str(out_file), "--commit", COMMIT], out=out, err=err) == 0
    assert out.getvalue() == "" and err.getvalue() == ""
    assert out_file.read_bytes() == expected
    out = io.StringIO()
    assert main(["aggregate", str(rows), "--commit", COMMIT], out=out, err=io.StringIO()) == 0
    assert out.getvalue().encode("utf-8") == expected


# RSA-AC15 (and AC 2): the figures of every group are those of RSA-B10 to RSA-B14, none a supervision figure
def test_rsa_ac15_ac2_no_group_holds_a_figure_of_the_supervision_report(tmp_path: Path) -> None:
    doc = build_doc(tmp_path, fixture_rows())
    groups = doc["groups"]
    every_group = [groups["all_runs"], groups["last_20_runs"],
                   *groups["engine_versions"].values(), *groups["workflow_versions"].values()]
    structure = {"machines", "runs", "segments", "period", "counts_only"}
    figures = {
        "finished_without_operator_stop",  # RSA-B10
        "no_operator_answer",  # RSA-B11
        "by_last_exit",
        "answers",  # RSA-B12
        "friction", "friction_events_per_run",  # RSA-B13
        "cost_usd", "running_time_s",  # RSA-B14
    }
    supervision = set(supervision_aggregate([])) - {"runs"}  # the figures of `report --supervision`
    assert {"unattended_rate", "undesigned_per_run", "agent_own_rescue_share", "relay_quality",
            "person_wait_s", "supervision_cost_per_run"} <= supervision
    for group in every_group:
        assert set(group) == structure | figures
        assert not supervision & set(group)
    # no key anywhere in the file is a supervision figure
    keys: set[str] = set()

    def walk(node: Any) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                keys.add(key)
                walk(value)

    walk(doc)
    assert not supervision & keys
    # RSA-B10 holds its count and its denominator and no unattended rate
    assert figure(groups["all_runs"]["finished_without_operator_stop"]) == (3, 5)


# PRR-AC9 (and AC 2): a start time with no offset orders as UTC against one that carries an offset
def test_prr_ac9_ac2_start_with_no_offset_orders_as_utc_against_one_with_an_offset(tmp_path: Path) -> None:
    rows = [
        make_row("m1", "wf/naive", 0, started_at="2026-01-10T09:00:00", ended_at="2026-01-10T09:30:00"),
        make_row("m1", "wf/offset", 0, started_at="2026-01-10T09:00:00+01:00",
                 ended_at="2026-01-10T09:45:00+01:00"),
        *[make_row("m1", f"wf/r{n:02d}", 0, started_at=day(n), ended_at=day(n)) for n in range(11, 30)],
    ]
    doc = build_doc(tmp_path, rows)
    assert doc["groups"]["all_runs"]["runs"] == 21
    # 09:00 with no offset is 09:00Z, later than 09:00+01:00 (08:00Z): the offset run falls out of the window
    assert doc["groups"]["last_20_runs"]["period"]["start"] == "2026-01-10T09:30:00"
    # the same rows in the other order give the same window
    again = build_doc(tmp_path / "again", list(reversed(rows)))
    assert again["groups"]["last_20_runs"] == doc["groups"]["last_20_runs"]


# PRR-AC9 (and AC 2): the time zone of the machine changes no byte of the aggregate
def test_prr_ac9_ac2_time_zone_of_the_machine_changes_no_byte(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    rows = [
        make_row("m1", "wf/a", 0, started_at="2026-03-29T01:30:00", ended_at="2026-03-29T02:30:00"),
        make_row("m1", "wf/b", 0, started_at="2026-03-29T01:45:00+00:00", ended_at="2026-03-29T03:30:00"),
        make_row("m1", "wf/c", 0, started_at="2026-03-28T23:00:00", ended_at="2026-03-29T00:10:00"),
    ]
    rendered = []
    try:
        for zone in ("Pacific/Auckland", "America/Los_Angeles"):
            monkeypatch.setenv("TZ", zone)
            time.tzset()
            rendered.append(render(build(load(write_rows(tmp_path / f"{len(rendered)}.jsonl", rows)), COMMIT)))
    finally:
        monkeypatch.undo()
        time.tzset()
    assert rendered[0] == rendered[1]
    assert json.loads(rendered[0])["groups"]["all_runs"]["period"] == {
        "start": "2026-03-29T00:10:00", "end": "2026-03-29T03:30:00",
    }


# RSA-AC16 (and AC 1, AC 2): the fixture rows give the expected aggregate the script gave for them
def test_rsa_ac16_ac1_ac2_fixture_aggregate_equals_the_expected_file(tmp_path: Path) -> None:
    loaded = load(write_rows(tmp_path / "rows.jsonl", fixture_rows()))
    assert not loaded.problems, loaded.problems
    doc = build(loaded, COMMIT)
    expected_bytes = EXPECTED_FILE.read_bytes()
    assert render(doc) == expected_bytes
    expected: dict[str, Any] = json.loads(expected_bytes)
    assert sorted(doc) == sorted(expected)
    assert doc["format"] == expected["format"]
    # group by group: every group, every version group, every count, denominator, period and figure
    assert sorted(doc["groups"]) == sorted(expected["groups"])
    for name, group in expected["groups"].items():
        if name in ("engine_versions", "workflow_versions"):
            assert sorted(doc["groups"][name]) == sorted(group), name
            for version, sub in group.items():
                assert doc["groups"][name][version] == sub, f"{name} {version}"
        else:
            assert doc["groups"][name] == group, name
