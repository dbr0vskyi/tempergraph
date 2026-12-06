"""Tests of the figures of the run statistics page (`site/statspage.py`), on fixture data files.

Each test carries the criterion of `run-statistics-page.spec.md` it proves and the `AC <n>` of the task.
A figure block is `<article class="figure-block">` and holds two tiles, `<div class="stat">`, one for all runs
and one for the last 20 runs.
"""

from __future__ import annotations

import math
import re
from collections.abc import Callable
from statistics import NormalDist
from typing import Any

import statspage

Make = Callable[..., dict[str, Any]]

BLOCK = re.compile(r'<article class="figure-block"[^>]*>(.*?)</article>', re.DOTALL)
TILE = re.compile(r'<div class="stat"[^>]*>(.*?)</div>', re.DOTALL)
NAMES = ("All runs", "Last 20 runs")


def text(markup: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup)).strip()


def blocks(markup: str) -> list[str]:
    return BLOCK.findall(markup)


def tiles(block: str) -> list[str]:
    return TILE.findall(block)


def page_tiles(data: dict[str, Any]) -> list[list[str]]:
    """For each of the five figure blocks, the text of its tile for all runs and its tile for the last 20 runs."""
    found = [[text(t) for t in tiles(b)] for b in blocks(statspage.render(data))]
    assert len(found) == 5
    assert all(len(pair) == 2 for pair in found)
    return found


def wilson(k: int, n: int) -> tuple[int, int]:
    z = NormalDist().inv_cdf(0.95)
    p = k / n
    denom = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / denom
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / denom
    return math.floor((centre - half) * 100 + 0.5), math.floor((centre + half) * 100 + 0.5)


def test_both_groups_of_a_figure_differ_only_in_name_and_digits(make_data: Make, make_group: Make, digits_only: Any) -> None:
    # RSP-AC2, AC 1
    data = make_data(
        make_group(40, finished=31, no_answer=12, answers_total=100, answers_per_run=2.5, events=200,
                   events_per_run=5.0, cost=(22, 14.5, 13.0), time=(40, 7200.0, 6000.0)),
        make_group(20, finished=15, no_answer=9, answers_total=30, answers_per_run=1.5, events=60,
                   events_per_run=3.0, cost=(11, 9.5, 8.0), time=(20, 5400.0, 5000.0)),
    )
    found = blocks(statspage.render(data))
    assert len(found) == 5
    for block in found:
        pair = tiles(block)
        assert len(pair) == 2
        assert [name in p for name, p in zip(NAMES, pair, strict=True)] == [True, True]
        normal = []
        for name, p in zip(NAMES, pair, strict=True):
            normal.append(digits_only(p.replace(name, "GROUP")))
        assert normal[0] == normal[1]


def test_each_figure_shows_the_count_and_the_denominator_of_the_file(make_data: Make, make_group: Make) -> None:
    # RSP-AC3, AC 1
    data = make_data(
        make_group(40, finished=31, no_answer=12, answers_total=100, answers_per_run=2.5, events=200,
                   events_per_run=5.0, cost=(22, 14.5, 13.0), time=(37, 7200.0, 6000.0)),
        make_group(20, finished=15, no_answer=9, answers_total=30, answers_per_run=1.5, events=60,
                   events_per_run=3.0, cost=(11, 9.5, 8.0), time=(20, 5400.0, 5000.0)),
    )
    all_runs, last = zip(*page_tiles(data), strict=True)
    assert "31 of 40" in all_runs[0]
    assert "12 of 40" in all_runs[1]
    assert "100 answers in 40 runs" in all_runs[2]
    assert "200 events in 40 runs" in all_runs[3]
    assert "22 of 40 runs with a measured cost" in all_runs[4]
    assert "37 of 40 runs with a measured running time" in all_runs[4]
    assert "15 of 20" in last[0]
    assert "9 of 20" in last[1]
    assert "30 answers in 20 runs" in last[2]
    assert "60 events in 20 runs" in last[3]
    assert "11 of 20 runs with a measured cost" in last[4]
    assert "20 of 20 runs with a measured running time" in last[4]


def test_a_group_of_fewer_than_10_runs_shows_counts_only(make_data: Make, make_group: Make) -> None:
    # RSP-AC4, AC 1
    for runs in (7, 9):
        small = make_group(runs, finished=runs - 3, no_answer=3, answers_total=11, answers_per_run=1.6,
                           events=20, events_per_run=2.9, cost=(4, 3.5, 3.0), time=(runs, 600.0, 600.0))
        data = make_data(make_group(40, finished=31, no_answer=12, answers_total=100, answers_per_run=2.5,
                                    events=200, events_per_run=5.0), small)
        _, last = zip(*page_tiles(data), strict=True)
        assert f"{runs - 3} of {runs}" in last[0]
        assert f"3 of {runs}" in last[1]
        assert f"11 answers in {runs} runs" in last[2]
        assert f"20 events in {runs} runs" in last[3]
        assert f"4 of {runs} runs with a measured cost" in last[4]
        joined = " ".join(last).lower()
        for banned in ("%", "interval", "per run", "mean", "median", "rate", "1.6", "2.9", "$"):
            assert banned not in joined, (runs, banned)


def test_a_group_of_10_runs_shows_rate_and_wilson_interval(make_data: Make, make_group: Make) -> None:
    # RSP-AC5, AC 1
    ten = make_group(10, finished=8, no_answer=3, answers_total=34, answers_per_run=3.417, events=25,
                     events_per_run=2.5)
    all_runs, _ = zip(*page_tiles(make_data(ten)), strict=True)
    low, high = wilson(3, 10)
    assert (low, high) == (13, 56)
    assert "3 of 10" in all_runs[1]
    assert f"30% of runs, 90% interval {low}% to {high}%" in all_runs[1]
    low, high = wilson(8, 10)
    assert f"80% of runs, 90% interval {low}% to {high}%" in all_runs[0]


def test_a_group_of_10_runs_shows_the_per_run_values_of_the_file(make_data: Make, make_group: Make) -> None:
    # RSP-AC6, AC 1
    ten = make_group(10, finished=8, no_answer=3, answers_total=34, answers_per_run=3.417, events=25,
                     events_per_run=2.5, cost=(8, 14.6025, 14.88), time=(10, 11515.4, 10303.2))
    all_runs, _ = zip(*page_tiles(make_data(ten)), strict=True)
    assert "3.42 answers per run" in all_runs[2]
    assert "2.50 friction events per run" in all_runs[3]
    assert "8 of 10 runs with a measured cost" in all_runs[4]
    assert "Cost per run: mean $14.60, median $14.88" in all_runs[4]
    assert "Running time per run: mean 3 h 12 min, median 2 h 52 min" in all_runs[4]


def test_a_value_is_the_files_and_not_recomputed(make_data: Make, make_group: Make) -> None:
    # RSP-AC7, AC 1
    ten = make_group(10, finished=8, no_answer=3, answers_total=35, answers_per_run=3.417, events=25,
                     events_per_run=2.5, time=(10, 3600.0, 3600.0))
    all_runs, _ = zip(*page_tiles(make_data(ten)), strict=True)
    assert "35 answers in 10 runs" in all_runs[2]
    assert "3.42" in all_runs[2]
    assert "3.5" not in all_runs[2]
    assert "mean 1 h 00 min" in all_runs[4]


def test_a_value_of_no_measured_run_is_not_a_number(make_data: Make, make_group: Make) -> None:
    # RSP-AC8, AC 1
    ten = make_group(10, finished=8, no_answer=3, answers_total=34, answers_per_run=3.417, events=25,
                     events_per_run=2.5, cost=(0, None, None))
    all_runs, _ = zip(*page_tiles(make_data(ten)), strict=True)
    tile = all_runs[4]
    assert "0 of 10 runs with a measured cost" in tile
    cost = re.search(r"Cost is not measured", tile)
    assert cost
    before_time = tile.split("Running time")[0]
    assert "$" not in before_time
    assert "mean" not in before_time.lower()
    assert "median" not in before_time.lower()
    assert "Running time per run: mean" in tile


def test_the_markup_of_a_figure_does_not_follow_its_direction(make_data: Make, make_group: Make, digits_only: Any) -> None:
    # RSP-AC9, AC 3
    higher = make_data(
        make_group(40, finished=20, no_answer=10, answers_total=60, answers_per_run=1.5, events=80, events_per_run=2.0,
                   cost=(30, 5.0, 4.0), time=(40, 3000.0, 2900.0)),
        make_group(20, finished=18, no_answer=15, answers_total=50, answers_per_run=2.5, events=90, events_per_run=4.5,
                   cost=(20, 9.0, 8.0), time=(20, 6000.0, 5900.0)),
    )
    lower = make_data(
        make_group(40, finished=30, no_answer=20, answers_total=120, answers_per_run=3.0, events=160, events_per_run=4.0,
                   cost=(30, 9.0, 8.0), time=(40, 6000.0, 5900.0)),
        make_group(20, finished=5, no_answer=2, answers_total=10, answers_per_run=0.5, events=20, events_per_run=1.0,
                   cost=(20, 2.0, 1.5), time=(20, 1000.0, 900.0)),
    )
    a = [digits_only(b) for b in blocks(statspage.render(higher))]
    b = [digits_only(b) for b in blocks(statspage.render(lower))]
    assert len(a) == len(b) == 5
    assert a == b


def test_no_difference_is_stated(make_data: Make, make_group: Make) -> None:
    # RSP-AC10, AC 3
    data = make_data(
        make_group(40, finished=20, no_answer=10, answers_total=60, answers_per_run=1.5, events=80, events_per_run=2.0),
        make_group(20, finished=5, no_answer=2, answers_total=10, answers_per_run=0.5, events=20, events_per_run=1.0),
    )
    main = statspage.render(data)
    plain = text(main)
    for arrow in "↑↓→←▲▼⇧⇩⬆⬇":
        assert arrow not in main
    assert not re.search(r"(?<![\w.:-])[+−-]\s?\d", plain)
    for word in ("better", "worse", "improving", "improve", "unchanged", "same as"):
        assert word not in plain.lower()
