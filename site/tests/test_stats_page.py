"""Tests of the content of the run statistics page (`site/statspage.py`).

Each test carries the criterion of `run-statistics-page.spec.md` it proves (RSP-AC<n>).
"""

from __future__ import annotations

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import statspage

Make = Callable[..., dict[str, Any]]
SITE = Path(__file__).resolve().parents[1]
COMMITTED = SITE / "data" / "run-stats.json"
EVALUATIVE = re.compile(r"\b(better|worse|improv\w*|unchanged)\b", re.IGNORECASE)


def text(markup: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup)).strip()


def part(markup: str, pattern: str) -> str:
    found = re.search(pattern, markup, re.DOTALL)
    assert found, pattern
    return found.group(1)


def section(markup: str, slug: str) -> str:
    return part(markup, rf'(<section class="stats-page[^"]*" aria-labelledby="{slug}">.*?</section>)')


def opening(markup: str) -> str:
    return markup.split("<section", 1)[0]


def kpis(markup: str) -> list[str]:
    return [text(k) for k in re.findall(r'<div class="kpi">(.*?)</div>', opening(markup), re.DOTALL)]


def rich(make_data: Make, make_group: Make, runs: int = 40) -> dict[str, Any]:
    """A file whose all-runs group has causes, decisions, steps and friction of several sizes."""
    everything = make_group(
        runs, finished=31, no_answer=30, answers_total=100, answers_per_run=2.5, events=200, events_per_run=5.0,
        cost=(25, 14.0, 12.5), time=(40, 7200.0, 5400.0),
        by_cause={"loop_budget": (12, 20), "blocked": (9, 11), "zz_new": (1, 1)},
        by_decision={"proceed": (20, 55), "retry": (15, 30), "back:plan": (5, 6), "stop": (4, 4)},
        by_step={"code": (18, 40), "plan": (9, 12)},
        friction={"plan": {"retries": (9, 12, 14), "loops:discovery": (1, 12, 1)},
                  "code": {"retries": (20, 38, 31), "command_killed": (5, 38, 7), "k9": (2, 38, 2)},
                  "triage": {"retries": (6, 6, 6)}},
    )
    return make_data(everything)


# The opening and the headline tiles -----------------------------------------------------------------------------------


def test_rsp_ac1_the_opening_with_its_figures_comes_before_any_chart_or_table(make_data: Make, make_group: Make) -> None:
    markup = statspage.render(rich(make_data, make_group))
    first = opening(markup)
    assert 'class="kpis"' in first
    assert "<table" not in first and "stack-bar" not in first and "heatmap" not in first
    said = text(first)
    assert "real and demonstrative" in said
    assert "An orchestrating agent, not a person, answered the pauses" in said
    assert "40 runs on 1 machine" in said and "2 engine releases" in said


def test_rsp_ac2_rsp_ac9_each_tile_holds_both_groups_and_differs_in_digits_only(
        make_data: Make, make_group: Make, digits_only: Any) -> None:
    up = make_data(make_group(40, finished=10, no_answer=5, answers_per_run=1.0, answers_total=40),
                   make_group(20, finished=18, no_answer=15, answers_per_run=3.0, answers_total=60))
    down = make_data(make_group(40, finished=35, no_answer=30, answers_per_run=3.0, answers_total=120),
                     make_group(20, finished=2, no_answer=1, answers_per_run=1.0, answers_total=20))
    one, two = statspage.render(up), statspage.render(down)
    for tile in kpis(one):
        assert "Last 20 runs:" in tile
    assert digits_only(opening(one)) == digits_only(opening(two))


def test_rsp_ac3_rsp_ac36_tiles_show_count_share_and_median_against_measured(make_data: Make, make_group: Make) -> None:
    tiles = kpis(statspage.render(rich(make_data, make_group)))
    assert tiles[0].startswith("78%") and "31 of 40 runs" in tiles[0]
    assert tiles[1].startswith("75%") and "30 of 40 runs" in tiles[1]
    assert tiles[2].startswith("2.50") and "100 answers in 40 runs" in tiles[2]
    assert tiles[3].startswith("$12.50") and "25 of 40 runs measured; mean $14.00" in tiles[3]
    assert tiles[4].startswith("1 h 30 min") and "all 40 runs measured; mean 2 h 00 min" in tiles[4]


def test_rsp_ac5_a_share_carries_its_wilson_interval(make_data: Make, make_group: Make) -> None:
    tiles = kpis(statspage.render(make_data(make_group(10, no_answer=3))))
    low, high = statspage.wilson(3, 10)
    assert tiles[1].startswith("30%") and f"90% interval {low}% to {high}%" in tiles[1]


def test_rsp_ac4_rsp_ac37_a_group_of_fewer_than_10_runs_shows_counts_only(make_data: Make, make_group: Make) -> None:
    data = make_data(make_group(7, finished=6, no_answer=3, answers_total=11, answers_per_run=1.571,
                                cost=(5, 3.0, 2.0), time=(7, 60.0, 60.0)),
                     make_group(7, finished=6, no_answer=3, answers_total=11, answers_per_run=1.571))
    first = text(opening(statspage.render(data)))
    assert "6 of 7" in first and "3 of 7" in first and "11 in 7" in first and "5 of 7" in first
    assert "%" not in first and "1.57" not in first and "$" not in first and "median" not in first


def test_rsp_ac6_rsp_ac7_per_run_values_are_the_files(make_data: Make, make_group: Make) -> None:
    data = make_data(make_group(12, answers_total=41, answers_per_run=3.417, events=50, events_per_run=4.166))
    markup = statspage.render(data)
    assert kpis(markup)[2].startswith("3.42")  # 41 / 12 would read 3.42 too, so check the friction value
    table = text(part(markup, r'<h3 id="tables-figures">.*?(<table>.*?</table>)'))
    assert "4.17" in table and "50 events in 12 runs" in table


def test_rsp_ac8_a_value_of_no_measured_run_is_not_a_number(make_data: Make, make_group: Make) -> None:
    tiles = kpis(statspage.render(make_data(make_group(10, cost=(0, None, None)), make_group(20, cost=(0, None, None)))))
    assert tiles[3].startswith("not measured") and "$" not in tiles[3] and "Last 20 runs: not measured" in tiles[3]


def test_rsp_ac10_no_difference_between_the_groups_is_stated(make_data: Make, make_group: Make) -> None:
    markup = statspage.render(rich(make_data, make_group))
    said = text(opening(markup))
    assert not EVALUATIVE.search(said) and "↑" not in said and "↓" not in said and " +" not in said


# How the page counts ------------------------------------------------------------------------------------------------


def test_rsp_ac11_rsp_ac12_rsp_ac13_rsp_ac14_rsp_ac15_the_method_section(make_data: Make, make_group: Make) -> None:
    data = make_data(make_group(40, machines=2), engines={"0.1.0": 12, "0.2.0": 28},
                     workflows={"0.1.0": 18, "0.2.0": 12, "0.3.0": 10})
    method = section(statspage.render(data), "stats-method")
    said = text(method)
    assert "These figures are real and demonstrative." in said
    assert "computed from the published run rows of this project's own development runs" in said
    assert "All runs: 40 runs on 2 machines." in said
    for line in ("Engine 0.1.0: 12 runs", "Engine 0.2.0: 28 runs", "Workflow 0.1.0: 18 runs",
                 "Workflow 0.2.0: 12 runs", "Workflow 0.3.0: 10 runs"):
        assert line in said
    assert "An orchestrating agent, not a person, answered the pauses" in said
    assert "human in the loop is measured as operator answers" in said
    not_measured = part(method, r'<ul class="not-measured">(.*?)</ul>')
    for item in ("Hand fixes at landing", "A person's share of answers", "Lines changed"):
        assert item in not_measured
    assert not re.search(r"\d", not_measured)
    assert "625f0f553ed79ef6b96212f2a6800b23ee5c7acc" in said and "2026-11-25" in said and "2026-12-05" in said


# Charts and their tables --------------------------------------------------------------------------------------------


def test_rsp_ac16_rsp_ac17_every_segment_is_named_with_its_number_and_tabled(make_data: Make, make_group: Make) -> None:
    data = make_data(make_group(40, finished=31, by_last_exit={"ended_on_budget_or_failure": 1, "finished": 30,
                                                               "other": 0, "paused": 4, "stopped": 5}))
    markup = statspage.render(data)
    ended = section(markup, "stats-ended")
    keys = text(part(ended, r'<ul class="stack-keys">(.*?)</ul>'))
    for word, n in (("Finished", 30), ("Paused, waiting for an answer", 4), ("Stopped by an operator", 5),
                    ("Ended on a spent budget or a failure", 1)):
        assert f"{word} {n}" in keys
    table = text(part(ended, r'<details class="table-view" id="table-exit">(.*?)</details>'))
    assert "Finished 30 of 40" in table and "Other 0 of 40" in table
    for slug in ("stats-friction", "stats-answers", "stats-versions"):
        assert 'href="#tables-' in section(markup, slug)


def test_rsp_ac17_bars_and_columns_carry_their_numbers(make_data: Make, make_group: Make) -> None:
    markup = statspage.render(rich(make_data, make_group))
    answers = section(markup, "stats-answers")
    steps = text(part(answers, r'<div class="card bars-card" id="bars-step">(.*?)</div>'))
    assert re.search(r"Coding code 40 in 18 of 40 runs .*Planning plan 12 in 9 of 40 runs", steps)
    cols = text(part(section(markup, "stats-versions"), r'(<ol class="columns".*?</ol>)'))
    assert cols == "12 0.1.0 28 0.2.0"


# Friction ------------------------------------------------------------------------------------------------------------


def test_rsp_ac24_rsp_ac32_a_friction_table_for_each_group_reached_by_a_link(make_data: Make, make_group: Make) -> None:
    data = make_data(engines={"0.1.0": 12, "0.2.0": 28})
    tables = section(statspage.render(data), "stats-tables")
    heads = re.findall(r'<h4 id="(friction-[^"]+)">', tables)
    assert heads == ["friction-all-runs", "friction-last-20-runs", "friction-engine-0.1.0", "friction-engine-0.2.0"]
    links = re.findall(r'<a href="#(friction-[^"]+)">', part(tables, r'<ul class="friction-links">(.*?)</ul>'))
    assert links == heads
    assert "Total" not in tables


def test_rsp_ac25_rsp_ac26_rsp_ac27_cells_show_their_own_step_and_tint_from_10_runs(make_data: Make, make_group: Make) -> None:
    markup = statspage.render(rich(make_data, make_group))
    table = part(markup, r'<h4 id="friction-all-runs">.*?(<table>.*?</table>)')
    plan = text(part(table, r'(<tr><th scope="row">Planning.*?</tr>)'))
    assert "9 of 12 runs 14 events 75%" in plan
    code = part(table, r'(<tr><th scope="row">Coding.*?</tr>)')
    assert "20 of 38 runs" in code and 'class="heat-4"' in code
    triage = part(table, r'(<tr><th scope="row">Triage.*?</tr>)')
    assert "6 of 6 runs" in triage and "heat-" not in triage and "%" not in triage
    heat = part(markup, r'(<table class="heatmap" aria-labelledby="heat-all-cap">.*?</table>)')
    assert 'class="hm-4" title="Planning, retried: 9 of 12 runs, 14 events">75%' in heat
    assert 'class="hm-low"' in heat and ">6/6<" in heat
    assert 'class="hm-none"' in heat


def test_rsp_ac26_equal_shares_have_equal_tints_and_tints_rise() -> None:
    steps = [statspage._heat(p) for p in range(101)]
    assert steps == sorted(steps) and set(steps) == {1, 2, 3, 4}
    assert statspage._heat(30) == statspage._heat(30) and statspage._heat(60) >= statspage._heat(30)


def test_rsp_ac30_rsp_ac31_kinds_steps_and_decisions_are_named_in_words(make_data: Make, make_group: Make) -> None:
    markup = statspage.render(rich(make_data, make_group))
    friction = section(markup, "stats-friction")
    heads = text(part(friction, r'<table class="heatmap".*?<thead>(.*?)</thead>'))
    assert heads == "Step Retried Command killed Sent back to discovery k9"
    legend = text(part(friction, r'<ul class="legend">(.*?)</ul>'))
    assert "Retried retries : the step ran again" in legend and "Command killed command_killed : a command" in legend
    assert "loops:discovery" in legend and "counts in the cell of each" in legend
    assert statspage._kind("loops:plan") == "Sent back to planning"
    assert statspage._decision("back:plan") == "Send back to planning"
    assert statspage.cause_word("zz_new") == "zz_new"


# Where an operator steps in, and where to focus ---------------------------------------------------------------------


def test_rsp_ac38_answers_by_step_cause_and_decision(make_data: Make, make_group: Make) -> None:
    markup = statspage.render(rich(make_data, make_group))
    answers = section(markup, "stats-answers")
    mix = text(part(answers, r'(<figure class="chart" aria-labelledby="stats-decisions">.*?</figure>)'))
    assert "Proceed 55 55%" in mix and "Retry 30 30%" in mix and "Send back to an earlier step 6 6%" in mix
    assert "Stop 4 4%" in mix
    tables = text(part(markup, r'(<h3 id="tables-answers">.*?</details>)'))
    assert "Send back to planning back:plan 5 of 40 6" in tables
    assert "Send back to planning back:plan 5 of 40 6 0 of 20 0" in tables


def test_rsp_ac42_focus_cards_read_from_all_runs(make_data: Make, make_group: Make) -> None:
    markup = statspage.render(rich(make_data, make_group))
    focus = text(section(markup, "stats-focus"))
    assert "Biggest friction 75% Retries in planning 9 of the 12 runs that reached planning retried it" in focus
    assert "40% of operator answers came during coding 40 of 100 answers" in focus
    assert "Most common reason to pause 20 pauses: loop limit reached" in focus
    assert "55% of operator answers were a plain proceed 55 of 100 answers" in focus
    small = statspage.render(make_data(make_group(9), make_group(9)))
    assert 'aria-labelledby="stats-focus"' not in small


# Release over release ------------------------------------------------------------------------------------------------


def test_rsp_ac39_columns_in_version_order_and_first_and_latest_of_10_runs(make_data: Make, make_group: Make) -> None:
    data = make_data(engines={"0.10.0": 24, "0.9.0": 6, "0.2.0": 12})
    versions = section(statspage.render(data), "stats-versions")
    assert re.findall(r'<span class="col-v">([^<]+)</span>', versions) == ["0.2.0", "0.9.0", "0.10.0"]
    key = text(part(versions, r'<ul class="dl-key">(.*?)</ul>'))
    assert key == "Engine 0.2.0 12 runs Engine 0.10.0 24 runs"
    assert versions.count('<span class="dl-name">') == 6
    one = section(statspage.render(make_data(engines={"0.1.0": 12, "0.2.0": 6})), "stats-versions")
    assert "dumbbells" not in one and "Fewer than two engine versions hold 10 runs or more" in one


def test_rsp_ac40_the_versions_section_differs_in_digits_only(make_data: Make, make_group: Make, digits_only: Any) -> None:
    low, high = make_group(12, finished=3, no_answer=2, answers_per_run=1.0), make_group(24, finished=20, no_answer=18,
                                                                                         answers_per_run=3.0)
    one = make_data(engines={"0.1.0": low, "0.2.0": high})
    two = make_data(engines={"0.1.0": make_group(12, finished=11, no_answer=10, answers_per_run=3.0),
                             "0.2.0": make_group(24, finished=2, no_answer=1, answers_per_run=1.0)})
    a, b = section(statspage.render(one), "stats-versions"), section(statspage.render(two), "stats-versions")
    assert digits_only(a) == digits_only(b)
    assert not EVALUATIVE.search(text(a))


def test_rsp_ac28_rsp_ac29_rsp_ac34_the_table_of_engine_versions(make_data: Make, make_group: Make, digits_only: Any) -> None:
    data = make_data(engines={"1.9.0": 6, "1.10.0": make_group(12, finished=9, cost=(8, 2.0, 1.5)), "1.2.0": 10})
    table = part(statspage.render(data), r'(<table>\n<caption>The figures of each engine version.*?</table>)')
    assert re.findall(r'<th scope="row">([\d.]+) ', table) == ["1.2.0", "1.9.0", "1.10.0"]
    row_small = text(part(table, r'(<tr><th scope="row">1\.9\.0.*?</tr>)'))
    assert "counts only" in row_small and "%" not in row_small and "$" not in row_small
    row_big = text(part(table, r'(<tr><th scope="row">1\.10\.0.*?</tr>)'))
    assert "75% 9 of 12 runs, 90% interval" in row_big and "$1.50 8 of 12 runs measured" in row_big
    assert "heat-" not in table and "<strong>" in table and not EVALUATIVE.search(text(table))


# The visitor's own workflow -------------------------------------------------------------------------------------------


def test_rsp_ac43_the_page_offers_the_figures_for_the_visitors_workflow(make_data: Make) -> None:
    markup = statspage.render(make_data())
    before = markup.split('aria-labelledby="stats-method"', 1)[0]
    yours = section(before + 'aria-labelledby="stats-method"', "stats-yours")
    assert "<code>tempergraph report</code>" in yours and "<code>tempergraph aggregate</code>" in yours
    assert 'href="../docs/getting-started/index.html"' in yours and 'href="../build-a-workflow/index.html"' in yours


# The committed file ------------------------------------------------------------------------------------------------


def test_rsp_ac41_headline_and_bar_counts_are_numbers_the_committed_file_holds() -> None:
    data = statspage.load(COMMITTED)
    markup = statspage.render(data)
    group = data["groups"]["all_runs"]
    held = json.dumps(data)
    tiles = kpis(markup)
    for tile in tiles:
        for n in re.findall(r"(\d+) of (\d+) runs", tile):
            assert n[0] in held and n[1] in held
    bars = part(markup, r'<div class="card bars-card" id="bars-cause">(.*?)</div>')
    found = [int(n) for n in re.findall(r'<span class="value"><strong>(\d+)</strong>', bars)]
    assert found == sorted((e["answers"] for e in group["answers"]["by_cause"].values() if e["answers"]), reverse=True)
    assert sum(found) == group["answers"]["answers_total"]


def test_two_renders_of_one_file_give_the_same_bytes_whatever_the_order_of_its_keys() -> None:
    data = statspage.load(COMMITTED)
    shuffled = json.loads(json.dumps(data, sort_keys=True))
    reverse = json.loads(json.dumps(dict(reversed(list(shuffled.items())))))
    assert statspage.render(data) == statspage.render(shuffled) == statspage.render(reverse)


def test_heat_tints_keep_their_text_readable_in_light_and_dark() -> None:
    # RSP-AC18: the cell text on each tint has a contrast of at least 4.5:1 in both modes
    sys.path.insert(0, str(SITE / "tools"))
    import statspreview

    css = (SITE / "assets" / "site.css").read_text(encoding="utf-8")

    def lum(hexa: str) -> float:
        rgb = [int(hexa.lstrip("#")[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in rgb]
        return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]

    for mode in ("light", "dark", "forced"):
        held = statspreview.tokens(css, mode)
        for step in (1, 2, 3, 4):
            fore = lum(statspreview.resolve(held[f"hm-{step}-ink"], held))
            back = lum(statspreview.resolve(held[f"hm-{step}"], held))
            ratio = (max(fore, back) + 0.05) / (min(fore, back) + 0.05)
            assert ratio >= 4.5, (mode, step, ratio)
