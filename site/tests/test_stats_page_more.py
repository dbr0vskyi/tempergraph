"""Tests of the headline row, the answer charts by decision and step and the figures by version of the run statistics
page (`site/statspage.py`). Each test carries the criterion of `run-statistics-page.spec.md` it proves.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from typing import Any

import pytest
import statspage

Make = Callable[..., dict[str, Any]]


def text(markup: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup)).strip()


def section(markup: str, ident: str) -> str:
    found = re.search(rf'id="{ident}".*?(?=<h2|</section>)', markup, re.DOTALL)
    assert found, ident
    return found.group(0)


def test_the_headline_row_holds_the_figures_of_all_runs_with_denominators(make_data: Make, make_group: Make) -> None:
    # RSP-AC36 (RSP-B35)
    group = make_group(40, no_answer=30, answers_total=100, answers_per_run=2.5, cost=(25, 9.0, 8.5), time=(40, 7300.0, 5400.0))
    said = text(section(statspage.render(make_data(group)), "stats-glance"))
    assert "40 runs on 1 machine, 2026-11-25 to 2026-12-05" in said
    assert "30 of 40 runs" in said and "75% of runs" in said
    assert "100 answers in 40 runs" in said and "2.50 answers per run" in said
    assert "25 of 40 runs measured" in said and "median $8.50" in said
    assert "40 of 40 runs measured" in said and "median 1 h 30 min" in said


def test_the_headline_row_of_fewer_than_10_runs_shows_counts_only(make_data: Make, make_group: Make) -> None:
    # RSP-AC37 (RSP-B35)
    group = make_group(7, no_answer=3, answers_total=9, cost=(4, None, None), time=(7, None, None))
    said = text(section(statspage.render(make_data(group)), "stats-glance").split('<div class="glance">')[1])
    assert "3 of 7 runs" in said and "9 answers in 7 runs" in said and "4 of 7 runs measured" in said
    assert "%" not in said and "median" not in said and "per run" not in said.replace("answers per run", "") and "interval" not in said


def test_the_headline_row_says_what_it_does_not_tell(make_data: Make) -> None:
    # RSP-AC36 (RSP-B35)
    said = text(section(statspage.render(make_data()), "stats-glance")).lower()
    assert "not what a run of your own would need" in said


def test_the_answer_charts_show_every_decision_and_step_of_the_file(make_data: Make, make_group: Make) -> None:
    # RSP-AC38 (RSP-B36)
    all_runs = make_group(40, by_decision={"proceed": (20, 30), "retry": (12, 15), "back:plan": (3, 3)},
                          by_step={"code": (14, 22), "triage": (5, 6)})
    last = make_group(20, by_decision={"retry": (4, 5)}, by_step={"code": (4, 5)})
    markup = statspage.render(make_data(all_runs, last))
    charts = re.findall(r"<figure\b.*?</figure>\s*(<table.*?</table>)", markup, re.DOTALL)
    decision, step = text(charts[2]), text(charts[3])
    for expected in ("proceed 20 of 40 30", "retry 12 of 40 15 4 of 20 5", "sent back to plan 3 of 40 3 0 of 20 0"):
        assert expected in decision, expected
    assert "code 14 of 40 22 4 of 20 5" in step and "triage 5 of 40 6 0 of 20 0" in step
    assert "back:plan" not in markup


def test_a_decision_the_page_has_no_words_for_is_shown_as_the_file_has_it(make_data: Make, make_group: Make) -> None:
    # RSP-AC38 (RSP-B36)
    markup = statspage.render(make_data(make_group(40, by_decision={"defer": (2, 2)})))
    assert "defer" in markup


def test_the_figures_by_version_follow_version_order_and_show_counts_only_below_10(make_data: Make, make_group: Make) -> None:
    # RSP-AC39 (RSP-B37)
    engines = {"0.10.0": make_group(24, no_answer=18, answers_total=30, answers_per_run=1.25, cost=(20, 5.0, 4.0), time=(24, 600.0, 540.0)),
               "0.9.0": make_group(6, no_answer=3, answers_total=8, cost=(2, None, None), time=(6, None, None)),
               "0.2.0": 10}
    markup = statspage.render(make_data(engines=engines))
    block = section(markup, "stats-trend")
    rows = re.findall(r"<tr><th scope=\"row\">([\d.]+)</th>(.*?)</tr>", block, re.DOTALL)
    assert [r[0] for r in rows[:3]] == ["0.2.0", "0.9.0", "0.10.0"]
    small, big = text(rows[1][1]), text(rows[2][1])
    assert "3 of 6" in small and "8 in 6 runs" in small and "2 of 6 measured" in small
    assert "%" not in small and "median" not in small and "per run" not in small.replace("in 6 runs", "")
    assert "18 of 24, 75%" in big and "30 in 24 runs, 1.25 per run" in big
    assert "20 of 24 measured, median $4.00" in big and "median 0 h 09 min" in big
    bars = re.findall(r'<li><span class="label">0\.(?:9|10)\.0.*?</li>', block, re.DOTALL)
    assert 'class="note">counts only' in bars[0] and 'class="track"' not in bars[0]
    assert 'class="track" style="--n:18;--d:24"' in bars[1]


def test_the_figures_by_version_do_not_depend_on_which_version_is_higher(make_data: Make, make_group: Make,
                                                                          digits_only: Callable[[str], str]) -> None:
    # RSP-AC40 (RSP-B37)
    def build(first: int, second: int) -> str:
        engines = {"0.1.0": make_group(20, no_answer=first, answers_total=first, answers_per_run=1.5),
                   "0.2.0": make_group(20, no_answer=second, answers_total=second, answers_per_run=2.5)}
        return statspage.render(make_data(engines=engines))

    a, b = build(5, 15), build(15, 5)
    assert a != b
    assert digits_only(section(a, "stats-trend")) == digits_only(section(b, "stats-trend"))
    said = text(section(a, "stats-trend")).lower()
    for word in ("better", "worse", "improv", "unchanged", "trend line"):
        assert word not in said, word


def test_the_trend_section_names_workflow_versions_too(make_data: Make) -> None:
    # RSP-AC39 (RSP-B37)
    block = section(statspage.render(make_data()), "stats-trend")
    assert "Engine version" in block and "Workflow version" in block


def test_every_number_of_the_new_blocks_is_in_the_committed_file() -> None:
    # RSP-AC41 (RSP-B7, RSP-B35 to RSP-B37)
    data = json.loads(statspage.Path(statspage.__file__).parent.joinpath(statspage.FILE).read_text(encoding="utf-8"))
    markup = statspage.render(data)
    fixed = text(re.sub(r"<(?:time|code)\b.*?</(?:time|code)>", " ", markup))
    held = json.dumps(data)
    group = data["groups"]["all_runs"]
    glance = text(section(markup, "stats-glance"))
    assert f"{group['runs']} runs on" in glance
    assert f"{group['answers']['answers_total']} answers in {group['runs']} runs" in glance
    for key, show in (("cost_usd", lambda v: f"${v:.2f}"),):
        assert f"median {show(group[key]['median'])}" in glance
    # every count of the answer charts is a count the file holds
    for field in ("by_decision", "by_step"):
        for name, entry in group["answers"][field].items():
            assert f"{entry['count']} of {entry['denominator']}" in markup
            assert f'"{name}"' in held
    assert fixed
