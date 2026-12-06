"""Tests of the text, the charts and the loading of the run statistics page (`site/statspage.py`).

Each test carries the criterion of `run-statistics-page.spec.md` it proves and the `AC <n>` of the task.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import statspage

Make = Callable[..., dict[str, Any]]


def text(markup: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup)).strip()


def part(markup: str, pattern: str) -> str:
    found = re.search(pattern, markup, re.DOTALL)
    assert found, pattern
    return found.group(1)


def disclaimer(markup: str) -> str:
    return text(part(markup, r'<div class="disclaimer">(.*?)</div>'))


def with_causes(make_data: Make, make_group: Make) -> dict[str, Any]:
    return make_data(
        make_group(79, finished=56, by_last_exit={"ended_on_budget_or_failure": 0, "finished": 57, "other": 0,
                                                  "paused": 5, "stopped": 17},
                   by_cause={"input": (16, 16), "blocked": (18, 24), "tool_access": (14, 20)}),
        make_group(20, finished=15, by_last_exit={"ended_on_budget_or_failure": 1, "finished": 14, "other": 0,
                                                  "paused": 2, "stopped": 3},
                   by_cause={"blocked": (3, 4)}),
    )


def test_disclaimer_then_figures_then_charts(make_data: Make, make_group: Make) -> None:
    # RSP-AC1, AC 2
    markup = statspage.render(make_data())
    disc = markup.index('class="disclaimer"')
    first_figure = markup.index('class="figure-block"')
    last_figure = markup.rindex('class="figure-block"')
    chart = markup.index("<figure")
    table = markup.index("<table")
    assert disc < first_figure <= last_figure < min(chart, table)
    assert markup.count('class="figure-block"') == 5
    assert "<footer" not in markup
    assert "<h1" in markup[:disc]


def test_the_disclaimer_says_what_the_figures_are(make_data: Make) -> None:
    # RSP-AC11, AC 2
    said = disclaimer(statspage.render(make_data())).lower()
    for phrase in ("real", "computed from the published run rows", "demonstrative", "own development runs"):
        assert phrase in said, phrase


def test_the_disclaimer_states_machines_runs_and_versions(make_data: Make, make_group: Make) -> None:
    # RSP-AC12, AC 2
    data = make_data(make_group(40, machines=2), engines={"0.1.0": 12, "0.2.0": 28},
                     workflows={"0.1.0": 18, "0.2.0": 12, "0.3.0": 10})
    said = disclaimer(statspage.render(data))
    assert "40 runs on 2 machines" in said
    assert "Engine 0.1.0: 12 runs" in said
    assert "Engine 0.2.0: 28 runs" in said
    assert "Workflow 0.1.0: 18 runs" in said
    assert "Workflow 0.2.0: 12 runs" in said
    assert "Workflow 0.3.0: 10 runs" in said
    assert said.index("Engine 0.1.0") < said.index("Engine 0.2.0") < said.index("Workflow 0.1.0")


def test_the_disclaimer_says_who_answered(make_data: Make) -> None:
    # RSP-AC13, AC 2
    said = disclaimer(statspage.render(make_data())).lower()
    assert "orchestrating agent, not a person, answered the pauses" in said
    assert "human in the loop is measured as operator answers" in said


def test_what_is_not_measured_is_listed_with_reasons_and_no_number(make_data: Make) -> None:
    # RSP-AC14, AC 2
    markup = statspage.render(make_data())
    listing = part(markup, r'<ul class="not-measured">(.*?)</ul>')
    items = re.findall(r"<li>(.*?)</li>", listing, re.DOTALL)
    assert len(items) == 3
    heads = [text(i).split(":")[0].strip().lower() for i in items]
    assert heads == ["hand fixes at landing", "a person's share of answers", "lines changed"]
    for item in items:
        words = text(item)
        assert ":" in words and len(words.split(":", 1)[1].split()) >= 4
        assert not re.search(r"\d", words)


def test_the_page_names_its_source_commit_and_period(make_data: Make, make_group: Make) -> None:
    # RSP-AC15, AC 2
    data = make_data(make_group(40, period={"start": "2026-11-25T21:29:47.365Z", "end": "2026-12-05T12:05:49.917Z"}),
                     commit="625f0f553ed79ef6b96212f2a6800b23ee5c7acc")
    said = text(statspage.render(data))
    assert "625f0f553ed79ef6b96212f2a6800b23ee5c7acc" in said
    assert "2026-11-25" in said
    assert "2026-12-05" in said


def test_a_table_follows_each_chart_and_holds_its_numbers(make_data: Make, make_group: Make) -> None:
    # RSP-AC16, AC 4
    markup = statspage.render(with_causes(make_data, make_group))
    charts = re.findall(r"<figure\b.*?</figure>\s*(<table.*?</table>)", markup, re.DOTALL)
    assert len(re.findall(r"<figure\b", markup)) == len(charts) == 6
    for chart, table in zip(re.findall(r"<figure\b.*?</figure>", markup, re.DOTALL), charts, strict=True):
        shown = re.findall(r"\d+ of \d+", text(chart))
        assert shown
        for number in shown:
            assert number in text(table), number
    causes = text(charts[1])
    assert "24" in causes and "20" in causes and "4" in causes  # the answers of each cause


def test_each_bar_carries_its_number_and_causes_are_sorted_by_name(make_data: Make, make_group: Make) -> None:
    # RSP-AC17, AC 4
    markup = statspage.render(with_causes(make_data, make_group))
    figures = re.findall(r"<figure\b.*?</figure>", markup, re.DOTALL)
    for figure in figures:
        assert "<svg" not in figure and "<canvas" not in figure and "<img" not in figure
        bars = re.findall(r"<li\b[^>]*>(.*?)</li>", figure, re.DOTALL)
        assert bars
        for bar in bars:
            assert re.search(r"\d+ of \d+", text(bar)), text(bar)
    assert 'aria-labelledby="' in figures[0]
    causes = [text(b) for b in re.findall(r"<li\b[^>]*>(.*?)</li>", figures[1], re.DOTALL)]
    names = [c.split(" ")[0] for c in causes[:3]]
    assert names == ["blocked", "input", "tool_access"]
    assert "blocked 18 of 79" in causes[0]
    assert "tool_access 0 of 20" in causes[-1] or any("tool_access 0 of 20" in c for c in causes)


def test_load_refuses_a_missing_file_naming_it(tmp_path: Path) -> None:
    # RSP-AC22, AC 5
    with pytest.raises(statspage.StatsError) as raised:
        statspage.load(tmp_path / "run-stats.json")
    assert str(raised.value) == "data/run-stats.json: is missing"


def test_load_refuses_a_file_that_is_not_json(tmp_path: Path, write_json: Callable[..., Path]) -> None:
    # RSP-AC22, AC 5
    with pytest.raises(statspage.StatsError, match=r"run-stats\.json: is not valid JSON"):
        statspage.load(write_json(tmp_path, "{not json"))


def test_load_refuses_an_unknown_format_version(tmp_path: Path, make_data: Make,
                                                write_json: Callable[..., Path]) -> None:
    # RSP-AC22, AC 5
    data = make_data()
    data["format"]["version"] = 3
    with pytest.raises(statspage.StatsError) as raised:
        statspage.load(write_json(tmp_path, data))
    message = str(raised.value)
    assert "run-stats.json" in message and "tempergraph-run-stats" in message and "version 3" in message
    data["format"] = {"name": "other", "version": 2}
    with pytest.raises(statspage.StatsError, match="has format other version 2"):
        statspage.load(write_json(tmp_path, data))


@pytest.mark.parametrize(
    ("path", "field"),
    [
        (("groups", "all_runs", "runs"), "groups.all_runs.runs"),
        (("groups", "last_20_runs", "by_last_exit", "stopped"), "groups.last_20_runs.by_last_exit.stopped"),
        (("groups", "all_runs", "cost_usd", "measured"), "groups.all_runs.cost_usd.measured"),
        (("groups", "all_runs", "answers", "answers_per_run"), "groups.all_runs.answers.answers_per_run"),
        (("groups", "engine_versions", "0.1.0"), "groups.engine_versions.0.1.0"),
        (("source", "commit"), "source.commit"),
        (("version_order",), "version_order"),
    ],
)
def test_load_names_a_missing_field(tmp_path: Path, make_data: Make, write_json: Callable[..., Path],
                                    path: tuple[str, ...], field: str) -> None:
    # RSP-AC22, AC 5
    data = make_data()
    node = data
    for key in path[:-1]:
        node = node[key]
    del node[path[-1]]
    with pytest.raises(statspage.StatsError) as raised:
        statspage.load(write_json(tmp_path, data))
    assert str(raised.value) == f"data/run-stats.json: lacks field {field}"


VERSION = "groups.engine_versions.0.1.0"


@pytest.mark.parametrize(
    ("path", "field"),
    [
        (("engine_versions", "0.1.0", "friction", "code", "retries", "runs"), f"{VERSION}.friction.code.retries.runs"),
        (("engine_versions", "0.1.0", "friction", "code", "retries", "events"), f"{VERSION}.friction.code.retries.events"),
        (("engine_versions", "0.1.0", "friction"), f"{VERSION}.friction"),
        (("engine_versions", "0.1.0", "finished_without_operator_stop"), f"{VERSION}.finished_without_operator_stop"),
        (("engine_versions", "0.1.0", "answers", "answers_per_run"), f"{VERSION}.answers.answers_per_run"),
        (("engine_versions", "0.1.0", "cost_usd", "mean"), f"{VERSION}.cost_usd.mean"),
        (("all_runs", "friction"), "groups.all_runs.friction"),
        (("last_20_runs", "friction", "code", "retries", "denominator"), "groups.last_20_runs.friction.code.retries.denominator"),
    ],
)
def test_load_names_a_figure_a_shown_group_lacks(tmp_path: Path, make_data: Make, write_json: Callable[..., Path],
                                                 path: tuple[str, ...], field: str) -> None:
    # RSP-AC35, AC 5
    data = make_data()
    node = data["groups"]
    for key in path[:-1]:
        node = node[key]
    del node[path[-1]]
    with pytest.raises(statspage.StatsError) as raised:
        statspage.load(write_json(tmp_path, data))
    assert str(raised.value) == f"data/run-stats.json: lacks field {field}"


def test_load_names_a_step_whose_kinds_are_not_an_object(tmp_path: Path, make_data: Make,
                                                         write_json: Callable[..., Path]) -> None:
    # RSP-AC35, AC 5
    data = make_data()
    data["groups"]["engine_versions"]["0.1.0"]["friction"]["code"] = 5
    with pytest.raises(statspage.StatsError) as raised:
        statspage.load(write_json(tmp_path, data))
    assert str(raised.value) == f"data/run-stats.json: lacks field {VERSION}.friction.code"


def test_load_needs_the_per_run_values_of_a_version_from_10_runs_only(tmp_path: Path, make_data: Make,
                                                                      write_json: Callable[..., Path]) -> None:
    # RSP-AC35, AC 5: a version of 7 runs has no per-run value to show; a version of 10 runs has
    data = make_data(engines={"0.1.0": 7, "0.2.0": 10})
    del data["groups"]["engine_versions"]["0.1.0"]["answers"]["answers_per_run"]
    statspage.load(write_json(tmp_path, data))
    del data["groups"]["engine_versions"]["0.2.0"]["answers"]["answers_per_run"]
    with pytest.raises(statspage.StatsError) as raised:
        statspage.load(write_json(tmp_path, data))
    assert str(raised.value) == "data/run-stats.json: lacks field groups.engine_versions.0.2.0.answers.answers_per_run"


def test_load_names_a_null_source_a_null_period_and_a_wrong_type(tmp_path: Path, make_data: Make,
                                                                  write_json: Callable[..., Path]) -> None:
    # RSP-AC22, AC 5
    data = make_data(commit=None)
    with pytest.raises(statspage.StatsError, match=r"lacks field source\.commit"):
        statspage.load(write_json(tmp_path, data))
    data = make_data()
    data["groups"]["all_runs"]["period"] = None
    with pytest.raises(statspage.StatsError, match=r"lacks field groups\.all_runs\.period"):
        statspage.load(write_json(tmp_path, data))
    data = make_data()
    data["groups"]["last_20_runs"]["runs"] = "twenty"
    with pytest.raises(statspage.StatsError, match=r"lacks field groups\.last_20_runs\.runs"):
        statspage.load(write_json(tmp_path, data))


def test_load_accepts_a_null_per_run_value_of_a_group_of_10_runs(tmp_path: Path, make_data: Make, make_group: Make,
                                                                  write_json: Callable[..., Path]) -> None:
    # RSP-AC8, AC 5
    data = make_data(make_group(10, cost=(0, None, None)))
    loaded = statspage.load(write_json(tmp_path, data))
    assert loaded["groups"]["all_runs"]["cost_usd"]["mean"] is None


def test_load_reads_the_committed_file_and_the_page_builds_from_it() -> None:
    # RSP-AC22, AC 5
    committed = Path(statspage.__file__).resolve().parent / "data" / "run-stats.json"
    loaded = statspage.load(committed)
    assert loaded["groups"]["all_runs"]["runs"] == json.loads(committed.read_text(encoding="utf-8"))["groups"]["all_runs"]["runs"]
    assert "{{" not in statspage.render(loaded)


def test_the_finished_bar_says_how_it_differs_from_the_headline(make_data: Make, make_group: Make) -> None:
    # RSP-AC16: two measures with similar names are told apart where the bar is shown
    markup = statspage.render(with_causes(make_data, make_group))
    chart = text(part(markup, r'(<figure class="chart" aria-labelledby="chart-exit">.*?</figure>)'))
    assert ('"Finished" counts every run whose last segment ended with the work done, including a run that had an '
            "operator's stop earlier.") in chart
    assert "The headline \"Finished without an operator's stop\" leaves those runs out, so it can be lower." in chart


def test_the_friction_headline_names_the_kinds_the_file_sums(make_data: Make, make_group: Make) -> None:
    # RSP-AC16, RSP-AC30: the kinds come from kinds_summed of the file, in plain words
    data = with_causes(make_data, make_group)
    data["groups"]["all_runs"]["friction_events_per_run"]["kinds_summed"] = ["command_killed", "loops:plan", "retries"]
    block = text(part(statspage.render(data), r'(<article class="figure-block" aria-labelledby="fig-friction">.*?</article>)'))
    assert "Kinds summed: killed commands, loops in plan, retries" in block
    assert "Kinds summed: killed commands, loops in code, retries" in block  # the other group, from its own list
