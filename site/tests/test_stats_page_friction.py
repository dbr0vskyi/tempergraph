"""Tests of the friction tables and the table of engine versions of the run statistics page (`site/statspage.py`).

Each test carries the criterion of `run-statistics-page.spec.md` it proves and the `AC <n>` of the task.
A friction table stands under an `h3` whose id is `friction-<group>`; the table of the five figures for each engine
version stands in the section whose heading id is `stats-versions`.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from typing import Any

import statspage

Make = Callable[..., dict[str, Any]]

HEAT = re.compile(r"\bheat-([1-4])\b")


def text(markup: str) -> str:
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", markup)).strip()


def friction_section(markup: str) -> str:
    return markup[markup.index('id="stats-friction"'):]


def versions_section(markup: str) -> str:
    return markup[markup.index('id="stats-versions"'):markup.index('id="stats-friction"')]


def friction_tables(markup: str) -> dict[str, str]:
    """The friction tables of the page by the id of the heading above each."""
    found = re.findall(r'<h3 id="(friction-[^"]+)">.*?</h3>\s*(<table.*?</table>)', friction_section(markup), re.DOTALL)
    return dict(found)


def rows(table: str) -> dict[str, list[str]]:
    """Each row of a table by the text of its row head, with its cells as markup."""
    body = table.split("<tbody>", 1)[1]
    return {
        text(head).split(" ")[0] if head.strip() else "": re.findall(r"<td\b[^>]*>.*?</td>", rest, re.DOTALL)
        for head, rest in re.findall(r'<tr><th scope="row">(.*?)</th>(.*?)</tr>', body, re.DOTALL)
    }


def columns(table: str) -> list[str]:
    return [text(h) for h in re.findall(r'<th scope="col">(.*?)</th>', table.split("<tbody>", 1)[0], re.DOTALL)]


def cell(table: str, step: str, kind: str) -> str:
    return rows(table)[step][columns(table)[1:].index(kind)]


def friction_data(make_data: Make, make_group: Make) -> dict[str, Any]:
    all_runs = make_group(40, friction={
        "code": {"command_killed": (1, 30, 1), "loops:plan": (2, 30, 3), "retries": (9, 30, 12)},
        "plan": {"retries": (3, 15, 5)},
        "tiny": {"retries": (1, 9, 1)},
    })
    last = make_group(20, friction={"code": {"retries": (3, 10, 4)}, "plan": {"retries": (6, 10, 7)}})
    first = make_group(12, friction={"a": {"k1": (4, 12, 6)}, "b": {"k2": (2, 5, 2)}})
    return make_data(all_runs, last, engines={"0.1.0": first, "0.2.0": 28})


def test_one_friction_table_for_each_group_with_the_steps_and_kinds_of_the_file(make_data: Make, make_group: Make) -> None:
    # RSP-AC24, AC 1
    tables = friction_tables(statspage.render(friction_data(make_data, make_group)))
    assert list(tables) == ["friction-all-runs", "friction-last-20-runs", "friction-engine-0.1.0", "friction-engine-0.2.0"]
    everything = tables["friction-all-runs"]
    assert columns(everything) == ["Step", "killed commands", "loops in plan", "retries"]
    assert list(rows(everything)) == ["code", "plan", "tiny"]
    first = tables["friction-engine-0.1.0"]
    assert columns(first) == ["Step", "k1", "k2"]
    assert list(rows(first)) == ["a", "b"]
    for table in tables.values():
        assert "total" not in text(table).lower()
        assert len(re.findall(r"<tr>", table.split("<tbody>", 1)[1])) == len(rows(table))


def test_a_cell_shows_the_runs_of_its_step_and_its_events_as_the_file_holds_them(make_data: Make, make_group: Make) -> None:
    # RSP-AC25, AC 1
    data = friction_data(make_data, make_group)
    tables = friction_tables(statspage.render(data))
    for key, table in (("all_runs", "friction-all-runs"), ("last_20_runs", "friction-last-20-runs")):
        for step, kinds in data["groups"][key]["friction"].items():
            for kind, held in kinds.items():
                shown = text(cell(tables[table], step, statspage._kind(kind)))
                assert f"{held['runs']} of {held['denominator']} runs" in shown
                assert statspage._plural(held["events"], "event", "events") in shown
    code = text(cell(tables["friction-all-runs"], "code", "retries"))
    plan = text(cell(tables["friction-all-runs"], "plan", "retries"))
    assert "9 of 30 runs" in code and "3 of 15 runs" in plan
    assert "of 40" not in code + plan


def test_a_step_of_10_runs_shows_a_whole_percent_and_a_tint_equal_shares_share(make_data: Make, make_group: Make) -> None:
    # RSP-AC26, AC 1
    tables = friction_tables(statspage.render(friction_data(make_data, make_group)))
    thirty_a = cell(tables["friction-all-runs"], "code", "retries")  # 9 of 30
    thirty_b = cell(tables["friction-last-20-runs"], "code", "retries")  # 3 of 10
    sixty = cell(tables["friction-last-20-runs"], "plan", "retries")  # 6 of 10
    assert "30%" in text(thirty_a) and "30%" in text(thirty_b) and "60%" in text(sixty)
    tints = [HEAT.search(c) for c in (thirty_a, thirty_b, sixty)]
    assert all(tints)
    steps = [int(t.group(1)) for t in tints if t]
    assert steps[0] == steps[1]
    assert steps[2] >= steps[1]
    assert 'style=' not in thirty_a + thirty_b + sixty


def test_a_step_reached_by_fewer_than_10_runs_shows_counts_only(make_data: Make, make_group: Make) -> None:
    # RSP-AC27, AC 1, AC 2
    data = friction_data(make_data, make_group)
    data["groups"]["last_20_runs"] = make_group(9, friction={"code": {"retries": (3, 9, 4)}})
    tables = friction_tables(statspage.render(data))
    tiny = cell(tables["friction-all-runs"], "tiny", "retries")  # 9 runs reached it, in a group of 40
    small = cell(tables["friction-last-20-runs"], "code", "retries")  # a group of 9 runs
    five = cell(tables["friction-engine-0.1.0"], "b", "k2")  # 5 runs reached it, in a group of 12
    for counted in (tiny, small, five):
        assert "%" not in counted and not HEAT.search(counted) and "track" not in counted and "<svg" not in counted
    assert "1 of 9 runs" in text(tiny) and "1 event" in text(tiny)
    assert "3 of 9 runs" in text(small)


def test_a_missing_pair_reads_no_counter_and_an_empty_group_keeps_its_table(make_data: Make, make_group: Make) -> None:
    # RSP-AC24, RSP-AC25, AC 1
    data = friction_data(make_data, make_group)
    data["groups"]["engine_versions"]["0.2.0"]["friction"] = {}
    tables = friction_tables(statspage.render(data))
    missing = cell(tables["friction-all-runs"], "plan", "killed commands")
    assert text(missing) == "no counter" and not re.search(r"\d", missing) and not HEAT.search(missing)
    assert "No friction counters in this group" in text(tables["friction-engine-0.2.0"])
    assert "<table" in tables["friction-engine-0.2.0"]
    assert text(cell(tables["friction-engine-0.1.0"], "a", "k1")) != "no counter"
    assert text(cell(tables["friction-engine-0.1.0"], "b", "k1")) == "no counter"


def test_the_table_of_engine_versions_follows_version_order_with_the_five_figures(make_data: Make, make_group: Make) -> None:
    # RSP-AC28, AC 2
    versions = {
        "1.9.0": make_group(11),
        "1.10.0": make_group(12, finished=9, cost=(8, 3.5, 3.0), answers_total=20, answers_per_run=1.67, events=30,
                             events_per_run=2.5),
        "1.2.0": make_group(10),
    }
    section = versions_section(statspage.render(make_data(engines=versions)))
    body = rows(re.search(r"<table.*?</table>", section, re.DOTALL).group(0))  # type: ignore[union-attr]
    assert list(body) == ["1.2.0", "1.9.0", "1.10.0"]
    assert all(len(cells) == 5 for cells in body.values())
    row = text(" ".join(body["1.10.0"]))
    assert "9 of 12" in row
    assert "20 answers in 12 runs" in row and "1.67 answers per run" in row
    assert "30 events in 12 runs" in row and "2.50 friction events per run" in row
    assert "8 of 12 runs with a measured cost" in row
    assert "Cost per run: mean $3.50, median $3.00" in row


def test_a_version_of_fewer_than_10_runs_shows_counts_only_and_one_of_10_or_more_its_rate(make_data: Make, make_group: Make) -> None:
    # RSP-AC29, AC 2
    versions = {
        "0.7.0": make_group(7, finished=4, no_answer=3, answers_total=11, answers_per_run=1.6, events=20, events_per_run=2.9),
        "0.9.0": make_group(9, finished=6),
        "0.10.0": make_group(10, finished=8, no_answer=3),
        "0.25.0": make_group(25, finished=18, no_answer=5, answers_total=40, answers_per_run=1.6),
    }
    markup = statspage.render(make_data(engines=versions))
    body = rows(re.search(r"<table.*?</table>", versions_section(markup), re.DOTALL).group(0))  # type: ignore[union-attr]
    for small in ("0.7.0", "0.9.0"):
        shown = " ".join(body[small])
        assert "%" not in shown and "interval" not in shown and "per run" not in shown and "mean" not in shown
        assert "track" not in shown and not HEAT.search(shown) and "style=" not in shown
    assert "4 of 7 runs" in text(" ".join(body["0.7.0"]))
    assert "6 of 9 runs" in text(" ".join(body["0.9.0"]))
    low, high = statspage.wilson(8, 10)
    assert f"80% of runs, 90% interval {low}% to {high}%" in text(" ".join(body["0.10.0"]))
    low, high = statspage.wilson(18, 25)
    assert f"72% of runs, 90% interval {low}% to {high}%" in text(" ".join(body["0.25.0"]))
    assert "1.60 answers per run" in text(" ".join(body["0.25.0"]))
    # the pooled windows keep RSP-B5
    window = statspage.render(make_data(last_20=make_group(10, finished=8, no_answer=3)))
    assert f"80% of runs, 90% interval {statspage.wilson(8, 10)[0]}% to {statspage.wilson(8, 10)[1]}%" in text(window)


def test_the_table_of_engine_versions_marks_no_version_better_or_worse(make_data: Make, make_group: Make, digits_only: Any) -> None:
    # RSP-AC34, AC 2
    def build(first: int, second: int) -> str:
        versions = {"0.1.0": make_group(12, finished=first, answers_total=first * 3, answers_per_run=first / 4,
                                        cost=(first, 1.0 * first, 1.0 * first)),
                    "0.2.0": make_group(30, finished=second, answers_total=second * 3, answers_per_run=second / 4,
                                        cost=(second, 1.0 * second, 1.0 * second))}
        return versions_section(statspage.render(make_data(engines=versions)))

    a, b = build(11, 9), build(4, 27)
    assert a != b
    assert digits_only(a) == digits_only(b)
    plain = text(a).lower()
    assert "changed together" in plain and "tasks of the runs differ" in plain and "show no trend" in plain
    for word in ("better", "worse", "improving", "unchanged", "difference"):
        assert word not in plain
    for arrow in "↑↓→←▲▼⇧⇩⬆⬇":
        assert arrow not in a
    assert not re.search(r"(?<![\w.:-])[+−-]\s?\d", text(a))


def test_kinds_are_named_in_words_and_the_legend_says_what_each_counts(make_data: Make, make_group: Make) -> None:
    # RSP-AC30, RSP-AC31, AC 3
    group = make_group(40, friction={"code": {"command_killed": (1, 30, 1), "k9": (1, 30, 1), "loops:plan": (2, 30, 3),
                                              "retries": (9, 30, 12)}})
    section = friction_section(statspage.render(make_data(group)))
    legend = text(re.search(r'<ul class="legend">(.*?)</ul>', section, re.DOTALL).group(1))  # type: ignore[union-attr]
    head = columns(friction_tables(statspage.render(make_data(group)))["friction-all-runs"])
    assert head == ["Step", "killed commands", "k9", "loops in plan", "retries"]
    for name in ("retries", "killed commands", "loops in plan"):
        assert re.search(rf"{name}\s*:", legend), name
    assert "k9" not in legend
    assert "counts in the cell of each" in text(section)


def test_every_cell_and_row_prints_numbers_and_the_tables_are_plain_markup(make_data: Make, make_group: Make) -> None:
    # RSP-AC26, RSP-AC28, AC 3, AC 4
    markup = statspage.render(friction_data(make_data, make_group))
    both = versions_section(markup) + friction_section(markup)
    tables = re.findall(r"<table.*?</table>", both, re.DOTALL)
    assert len(tables) == 5
    for table in tables:
        assert "<caption>" in table and 'scope="col"' in table and 'scope="row"' in table
        for td in re.findall(r"<td\b[^>]*>.*?</td>", table, re.DOTALL):
            assert re.search(r"\d", td) or text(td) in ("no counter", "No friction counters in this group"), td
    assert "style=" not in both
    for banned in ("<script", "<form", "hidden", "<details", "<input", "<select", "http://", "https://"):
        assert banned not in both.lower(), banned


def test_the_list_of_links_reaches_the_heading_of_each_groups_table(make_data: Make, make_group: Make) -> None:
    # RSP-AC32, AC 4
    markup = statspage.render(friction_data(make_data, make_group))
    links = re.search(r'<ul class="friction-links">(.*?)</ul>', friction_section(markup), re.DOTALL)
    assert links
    fragments = re.findall(r'<a href="#([^"]+)">', links.group(1))
    tables = friction_tables(markup)
    assert fragments == list(tables)
    for fragment in fragments:
        assert markup.count(f'id="{fragment}"') == 1
    assert markup.index("friction-links") < markup.index(f'id="{fragments[0]}"')


def test_two_renders_of_one_file_give_the_same_bytes_whatever_the_order_of_its_keys(make_data: Make, make_group: Make) -> None:
    # RSP-AC24, RSP-AC28, AC 5
    def reverse(node: Any) -> Any:
        if isinstance(node, dict):
            return {key: reverse(node[key]) for key in reversed(list(node))}
        return node

    data = friction_data(make_data, make_group)
    assert statspage.render(data) == statspage.render(reverse(data))
    assert statspage.render(data) == statspage.render(friction_data(make_data, make_group))
