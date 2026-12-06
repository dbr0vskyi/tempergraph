"""Tests of loading the data file of the run statistics page (`site/statspage.py`).

Each test carries the criterion of `run-statistics-page.spec.md` it proves.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import statspage

Make = Callable[..., dict[str, Any]]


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
