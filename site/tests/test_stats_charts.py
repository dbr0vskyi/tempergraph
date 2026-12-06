"""Tests of the charts of the run statistics page (`site/statscharts.py`): nobody looks at them while they are built, so
each is checked by arithmetic on the SVG that the page holds.

Each test carries the criterion of `run-statistics-charts.spec.md` it proves (RSC-AC6 to RSC-AC8).
"""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

import statscharts
import statspage

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import statspreview  # noqa: E402

Make = Callable[..., dict[str, Any]]
NS = "{http://www.w3.org/2000/svg}"
DATA = Path(__file__).resolve().parents[1] / "data" / "run-stats.json"
CSS = statspreview.CSS.read_text(encoding="utf-8")


def svgs(markup: str) -> list[ET.Element]:
    return [ET.fromstring(s.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)) for s in re.findall(r"<svg\b.*?</svg>", markup, re.DOTALL)]


def vbox(svg: ET.Element) -> tuple[float, float]:
    _, _, w, h = (float(x) for x in svg.get("viewBox", "").split())
    return w, h


def texts(svg: ET.Element) -> list[tuple[str, float, float, str, str, float]]:
    return [("".join(t.itertext()), float(t.get("x")), float(t.get("y")), t.get("text-anchor"), t.get("class"), float(t.get("font-size")))
            for t in svg.iter(NS + "text")]


def box(t: tuple[str, float, float, str, str, float]) -> tuple[float, float, float, float]:
    s, x, y, anchor, _, size = t
    w = 0.6 * size * len(s)
    left = x if anchor == "start" else x - w / 2 if anchor == "middle" else x - w
    return left, y - size, left + w, y + 0.25 * size


def with_data(make_data: Make, make_group: Make, **kw: Any) -> dict[str, Any]:
    return make_data(
        all_runs=make_group(40, answers_total=100, answers_per_run=2.5, events=200, events_per_run=5.0, no_answer=8,
                            by_decision={"proceed": (10, 40), "retry": (8, 30), "back:code": (3, 4), "back:plan": (1, 2), "stop": (2, 2)},
                            by_cause={"loop_budget": (9, 30), "input": (4, 5)}, by_step={"code": (12, 50), "plan": (4, 6), "discovery": (3, 3)},
                            by_last_exit={"finished": 25, "paused": 6, "stopped": 8, "ended_on_budget_or_failure": 1, "other": 0}),
        engines=kw.get("engines", {"0.9.0": make_group(25, no_answer=2, finished=20, answers_per_run=1.0, events_per_run=2.0),
                                   "0.10.0": make_group(3), "0.11.0": make_group(30, no_answer=15, finished=24, answers_per_run=3.5, events_per_run=6.5)}),
        workflows=None,
    )


@pytest.fixture
def page(make_data: Make, make_group: Make) -> tuple[dict[str, Any], str]:
    data = with_data(make_data, make_group)
    return data, statspage.render(data)


# RSC-AC6 -------------------------------------------------------------------------------------------------------------


def test_every_chart_is_a_labelled_image_inside_its_viewbox_with_texts_that_fit_and_do_not_touch(page: tuple[dict[str, Any], str]) -> None:
    # RSC-AC6
    _, markup = page
    found = svgs(markup)
    assert len(found) >= 10
    for svg in found:
        assert svg.get("role") == "img" and svg.get("aria-label")
        w, h = vbox(svg)
        assert w <= 360
        boxes = []
        for t in texts(svg):
            assert t[5] >= 13, t  # 13 units at 0.88 of the size stays at 11 px on a phone
            b = box(t)
            assert b[0] >= 0 and b[2] <= w and b[1] >= 0 and b[3] <= h, (t, w, h)
            boxes.append((t, b))
        for i, (t1, a) in enumerate(boxes):
            for t2, b in boxes[i + 1:]:
                assert a[2] <= b[0] or b[2] <= a[0] or a[3] <= b[1] or b[3] <= a[1], (t1[0], t2[0])
    ids = re.findall(r'\bid="([^"]+)"', markup)
    assert len(ids) == len(set(ids))


def test_the_real_data_file_gives_charts_that_fit_too() -> None:
    # RSC-AC6
    markup = statspage.render(statspage.load(DATA))
    for svg in svgs(markup):
        w, h = vbox(svg)
        for i, t in enumerate(texts(svg)):
            b = box(t)
            assert b[0] >= 0 and b[2] <= w and b[1] >= 0 and b[3] <= h, t
            for u in texts(svg)[i + 1:]:
                c = box(u)
                assert b[2] <= c[0] or c[2] <= b[0] or b[3] <= c[1] or c[3] <= b[1], (t[0], u[0])


# RSC-AC1: the heat map ------------------------------------------------------------------------------------------------


def heat_cells(markup: str) -> list[tuple[str, str, str]]:
    return re.findall(r'<span class="hm-cell (hm-[\w]+)" title="([^"]*)">([^<]*)</span>', markup[markup.index('id="vis-heat"'):markup.index('id="vis-ended"')])


def test_each_heat_cell_has_the_tint_of_its_percent_and_a_cell_of_fewer_than_10_runs_has_counts_and_no_tint(make_data: Make, make_group: Make) -> None:
    # RSC-AC1
    friction = {"code": {"retries": (0, 30, 0), "loops:plan": (3, 30, 4), "command_killed": (9, 30, 9), "loops:code": (15, 30, 20)},
                "tiny": {"retries": (2, 9, 3)}, "plan": {"retries": (30, 30, 30)}}
    data = make_data(all_runs=make_group(40, friction=friction), last_20=make_group(20, friction={"code": {"retries": (1, 20, 1)}}), engines={"1.0.0": make_group(12), "1.1.0": make_group(5)})
    cells = heat_cells(statspage.render(data))
    seen = set()
    for cls, title, shown in cells:
        found = re.search(r": (\d+) of (\d+) runs", title)
        if cls == "hm-none":
            assert title == "no counter" and shown == ""
            continue
        assert found
        runs, den = int(found.group(1)), int(found.group(2))
        if den < 10:
            assert cls == "hm-low" and shown == f"{runs}/{den}" and "%" not in shown
            continue
        share = (200 * runs + den) // (2 * den)
        expected = 0 if runs == 0 else 1 if share < 10 else 2 if share < 25 else 3 if share < 50 else 4
        assert cls == f"hm-{expected}" and shown == f"{share}%" and title.endswith(f"{share}%")
        seen.add(expected)
    assert seen == {0, 1, 2, 3, 4}
    assert any(c[0] == "hm-low" for c in cells) and any(c[0] == "hm-none" for c in cells)


def test_the_heat_maps_are_all_runs_last_20_and_the_latest_version_of_10_runs_and_rows_follow_the_pipeline(make_data: Make, make_group: Make) -> None:
    # RSC-AC1
    friction = {"outcome": {"retries": (1, 20, 1)}, "code": {"retries": (1, 20, 1)}, "zzz": {"retries": (1, 20, 1)}, "triage": {"retries": (1, 20, 1)}}
    data = make_data(all_runs=make_group(40, friction=friction), last_20=make_group(20, friction=friction),
                     engines={"1.0.0": make_group(12), "1.1.0": make_group(15), "1.2.0": make_group(4)})
    markup = statspage.render(data)
    part = markup[markup.index('id="vis-heat"'):markup.index('id="vis-ended"')]
    heads = re.findall(r"<h4>(.*?) <small>", part)
    assert heads == ["All runs", "Last 20 runs", "Engine 1.1.0"]
    first = part.split('<div class="hm">')[1]
    assert re.findall(r'<span class="hm-step">(\w*)</span>', first) == ["", "triage", "code", "outcome", "zzz"]
    assert part.count("hm-legend") == 1 and "no counter" in part and "fewer than 10 runs" in part


# RSC-AC2: bars --------------------------------------------------------------------------------------------------------


def test_bar_lengths_are_value_times_one_scale_sorted_with_values_inside_only_when_they_fit() -> None:
    # RSC-AC2
    svg = ET.fromstring(statscharts.bars_chart("b", "T", [("small", 2), ("big", 120), ("mid", 40), ("zero", 0), ("tie", 40)], "x").replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1))
    bars = [(float(r.get("width")), r.find(NS + "title").text) for r in svg.iter(NS + "rect")]
    scale = 296 / 120
    assert [t.split(":")[0] for _, t in bars] == ["big", "mid", "tie", "small"]
    for width, title in bars:
        assert abs(width - int(title.split(": ")[1]) * scale) <= 0.5
    for t in texts(svg):
        if t[0].isdigit():
            fits = float(t[0]) * scale > 0.6 * 13 * len(t[0]) + 8
            assert (t[4] == "tin") == fits, t
            assert t[3] == ("end" if fits else "start")
    assert [t[0] for t in texts(svg) if not t[0].isdigit()] == ["big", "mid", "tie", "small", "zero"]


def test_the_answer_bars_of_the_page_hold_the_answers_of_the_data_by_step_and_by_cause(page: tuple[dict[str, Any], str]) -> None:
    # RSC-AC2
    data, markup = page
    part = markup[markup.index('id="vis-answers"'):markup.index('id="vis-versions"')]
    found = svgs(part)
    assert len(found) == 4
    for svg, (field, key) in zip(found, [("by_step", "all_runs"), ("by_step", "last_20_runs"), ("by_cause", "all_runs"), ("by_cause", "last_20_runs")]):
        want = sorted(((n, e["answers"]) for n, e in data["groups"][key]["answers"][field].items() if e["answers"]), key=lambda it: (-it[1], it[0]))
        got = [(t[0], int(n[0])) for t, n in zip([t for t in texts(svg) if not t[0].isdigit()], [t for t in texts(svg) if t[0].isdigit()])]
        assert got == want


# RSC-AC3: stacked bars -------------------------------------------------------------------------------------------------


def test_stacked_segments_have_widths_in_proportion_two_unit_gaps_and_a_count_under_each(page: tuple[dict[str, Any], str]) -> None:
    # RSC-AC3
    data, markup = page
    part = markup[markup.index('id="vis-ended"'):markup.index('id="vis-mix"')]
    svg = svgs(part)[0]
    rows = statscharts.ended_rows(data)
    assert [r[0] for r in rows] == ["All runs, 40 runs", "Last 20 runs, 20 runs", "Engine 0.9.0, 25 runs", "Engine 0.11.0, 30 runs"]
    rects = [r for r in svg.iter(NS + "rect") if r.get("height") == "16"]
    cursor = 0
    for label, counts in rows:
        k = sum(1 for c in counts if c)
        mine = rects[cursor:cursor + k]
        cursor += k
        usable = 356 - 2 * (k - 1)
        xs = [float(r.get("x")) for r in mine]
        ws = [float(r.get("width")) for r in mine]
        for w, c in zip(ws, [c for c in counts if c]):
            assert abs(w - c / sum(counts) * usable) <= 0.5
        for i in range(k - 1):
            assert abs(xs[i + 1] - (xs[i] + ws[i]) - 2) <= 0.05
        assert abs(xs[0] - 2) <= 0.05 and abs(xs[-1] + ws[-1] - 358) <= 0.5
    shown = [t[0] for t in texts(svg) if t[4] == "t" and t[0].isdigit()]
    assert shown == [str(c) for _, counts in rows for c in counts if c]
    legend = [t[0] for t in texts(svg) if t[4] == "t2"]
    assert legend == ["finished", "paused", "stopped", "failed", "other"]
    assert len(svg.findall(f".//{NS}pattern")) == 4  # four kinds have a pattern, so no kind is told apart by colour alone


def test_the_decision_mix_adds_up_to_the_answers_and_names_sent_back_decisions_together(page: tuple[dict[str, Any], str]) -> None:
    # RSC-AC3
    data, _ = page
    assert statscharts.mix_counts(data["groups"]["all_runs"]) == [40, 30, 6, 2, 0]
    assert statscharts.mix_rows(data)[0][0] == "All runs, 100 answers"
    assert statscharts.segments([0, 5, 5]) == [(2.0, 0.0), (2.0, 177.0), (181.0, 177.0)]


# RSC-AC4: per-version charts ------------------------------------------------------------------------------------------


def version_svgs(markup: str, kind: str) -> list[ET.Element]:
    start = markup.index(f'id="vis-version-{kind}"')
    end = markup.index("<h3", start + 10) if "<h3" in markup[start + 10:] else len(markup)
    return svgs(markup[start:end])


def axis_of(svg: ET.Element) -> tuple[float, float, float]:
    """The y of zero, the y of the top tick and the value of the top tick, read from the chart's own lines and labels."""
    lines = {l.get("class"): [] for l in svg.iter(NS + "line")}
    ys = sorted({float(l.get("y1")) for l in svg.iter(NS + "line") if l.get("class") in ("axis", "grid")})
    ticks = [t for t in texts(svg) if t[1] == statscharts.LEFT - 6]
    top = max(ticks, key=lambda t: -t[2])
    value = float(re.sub(r"[^\d.]", "", top[0]))
    return ys[-1], ys[0], value


def test_a_point_stands_at_value_times_scale_with_a_whisker_for_a_share_and_a_hollow_marker_for_a_small_version(page: tuple[dict[str, Any], str]) -> None:
    # RSC-AC4
    data, markup = page
    charts = version_svgs(markup, "engine")
    assert len(charts) == 6
    share = charts[0]
    y0, ytop, top = axis_of(share)
    assert top == statscharts.nice(statspage.wilson(15, 30)[1])  # the axis reaches the highest whisker, from zero
    scale = (y0 - ytop) / top
    points = {c.find(NS + "title").text.split(":")[0]: float(c.get("cy")) for c in share.iter(NS + "circle") if c.get("class") == "f1"}
    assert set(points) == {"0.9.0", "0.11.0"}  # 0.10.0 has 3 runs
    for version, count, den in (("0.9.0", 2, 25), ("0.11.0", 15, 30)):
        assert abs(points[version] - (y0 - 100 * count / den * scale)) <= 0.5
    hollow = [c for c in share.iter(NS + "circle") if c.get("class") == "hollow"]
    assert len(hollow) == 1 and float(hollow[0].get("cy")) == y0 and "3 runs" in hollow[0].find(NS + "title").text
    whiskers = [l for l in share.iter(NS + "line") if l.get("class") == "k1" and l.get("x1") == l.get("x2")]
    low, high = statspage.wilson(15, 30)
    assert any(abs(float(l.get("y1")) - (y0 - low * scale)) <= 0.5 and abs(float(l.get("y2")) - (y0 - high * scale)) <= 0.5 for l in whiskers)
    assert not any(float(l.get("x1")) == float(hollow[0].get("cx")) for l in whiskers)
    names = [t[0] for t in texts(share) if t[1] == float(hollow[0].get("cx"))]
    assert "n=3" in names and not any("%" in n for n in names)


def test_every_chart_of_a_row_shares_the_x_positions_and_a_line_is_dashed_only_across_a_gap(page: tuple[dict[str, Any], str]) -> None:
    # RSC-AC4
    _, markup = page
    xs = [sorted({round(float(c.get("cx")), 2) for c in svg.iter(NS + "circle") if c.get("class") in ("f1", "hollow")}) for svg in version_svgs(markup, "engine")]
    assert xs[0] == xs[3]  # shares: point, hollow marker, point at the same three places
    assert len(xs[0]) == 3
    for svg in version_svgs(markup, "engine"):
        joins = [l for l in svg.iter(NS + "line") if l.get("class", "").startswith("k1") and l.get("x1") != l.get("x2") and abs(float(l.get("y2")) - float(l.get("y1"))) >= 0 and float(l.get("x2")) - float(l.get("x1")) > 7]
        assert len(joins) == 1 and "dash" in joins[0].get("class")  # 0.9.0 to 0.11.0 skips 0.10.0
    adjacent = statscharts.version_chart("a", "engine", ["1", "2", "3"], {v: {"runs": 20, "no_operator_answer": {"count": c, "denominator": 20}, **{k: {} for k in ()}} for v, c in (("1", 2), ("2", 4), ("3", 6))}, statscharts.METRICS[0])[0]
    line = [l for l in ET.fromstring(adjacent.replace("<svg ", '<svg xmlns="http://www.w3.org/2000/svg" ', 1)).iter(NS + "line") if (l.get("class") or "").startswith("k1") and l.get("x1") != l.get("x2")]
    assert [l.get("class") for l in line if float(l.get("x2")) - float(l.get("x1")) > 7] == ["k1", "k1"]


def test_per_run_and_median_charts_start_at_zero_and_label_the_first_and_the_last_point(page: tuple[dict[str, Any], str]) -> None:
    # RSC-AC4
    data, markup = page
    charts = version_svgs(markup, "engine")
    for svg, (getter, show) in zip(charts[1:3], (("answers_per_run", "{:.2f}"), ("per_run", "{:.2f}"))):
        y0, ytop, top = axis_of(svg)
        scale = (y0 - ytop) / top
        labels = [t[0] for t in texts(svg) if t[4] == "t"]
        assert len(labels) == 2
        group = data["groups"]["engine_versions"]
        want = [group["0.9.0"]["answers"][getter] if getter == "answers_per_run" else group["0.9.0"]["friction_events_per_run"]["per_run"],
                group["0.11.0"]["answers"][getter] if getter == "answers_per_run" else group["0.11.0"]["friction_events_per_run"]["per_run"]]
        assert labels == [show.format(v) for v in want]
        ys = sorted(float(c.get("cy")) for c in svg.iter(NS + "circle") if c.get("class") == "f1")
        assert [round(y, 1) for y in ys] == sorted(round(y0 - v * scale, 1) for v in want)
        assert ytop < y0
    assert all(texts(svg)[0][0] in ("0", "0%", "$0", "0 h") for svg in charts)


def test_a_version_of_fewer_than_10_runs_has_no_point_no_rate_and_no_median_on_any_chart(page: tuple[dict[str, Any], str]) -> None:
    # RSC-AC4
    _, markup = page
    for kind in ("engine", "workflow"):
        for svg in version_svgs(markup, kind):
            for c in svg.iter(NS + "circle"):
                assert c.get("class") in ("f1", "hollow")
            hollow = {round(float(c.get("cx")), 2) for c in svg.iter(NS + "circle") if c.get("class") == "hollow"}
            for t in texts(svg):
                if round(t[1], 2) in hollow:
                    assert re.fullmatch(r"n=\d|\d+\.\d+\.\d+", t[0]), t
            for c in svg.iter(NS + "circle"):
                if c.get("class") == "hollow":
                    assert float(c.get("cy")) == axis_of(svg)[0]


def test_the_sentence_under_a_chart_says_from_first_to_last_with_one_template_whichever_way_it_moved(make_data: Make, make_group: Make) -> None:
    # RSC-AC5
    def build(first: int, last: int) -> str:
        data = make_data(engines={"1.0.0": make_group(20, no_answer=first), "1.1.0": make_group(4), "1.2.0": make_group(20, no_answer=last)},
                         workflows={"0.1.0": 3, "0.2.0": 3})
        return statspage.render(data)

    texts_ = {}
    for name, (a, b) in {"down": (14, 4), "up": (4, 14), "same": (8, 8)}.items():
        markup = build(a, b)
        start = markup.index('id="vis-version-engine"')
        card = re.findall(r'<p class="sentence">(.*?)</p>', markup[start:])
        texts_[name] = card[0]
    assert texts_["down"] == "Share of runs with no operator answer: from 70% in 1.0.0 to 20% in 1.2.0, between the first and the last version of 10 runs or more."
    assert texts_["up"] == "Share of runs with no operator answer: from 20% in 1.0.0 to 70% in 1.2.0, between the first and the last version of 10 runs or more."
    assert texts_["same"] == "Share of runs with no operator answer: from 40% in 1.0.0 to 40% in 1.2.0, between the first and the last version of 10 runs or more."
    shape = lambda s: re.sub(r"\d+", "#", s)
    assert shape(texts_["down"]) == shape(texts_["up"]) == shape(texts_["same"])
    markup = build(14, 4)
    assert "Versions changed together and the tasks of the runs differ" in markup
    for banned in ("better", "worse", "improv", "unchanged", "regress"):
        assert banned not in markup[markup.index('id="stats-visual"'):markup.index('id="stats-charts"')].lower(), banned
    workflow = re.findall(r'<p class="sentence">(.*?)</p>', markup[markup.index('id="vis-version-workflow"'):])
    assert all("no version has 10 runs or more" in s for s in workflow)
    assert statscharts.version_sentence("X", [("a", "1")]) == "X: 1 in a, the only version of 10 runs or more."


def test_the_figures_of_the_charts_come_from_the_data_file() -> None:
    # RSC-AC7
    data = statspage.load(DATA)
    markup = statspage.render(data)
    ints = set(re.findall(r"\d+", json.dumps(data)))
    allowed = set()
    for kind in ("engine_versions", "workflow_versions"):
        for g in data["groups"][kind].values():
            for part in ("no_operator_answer", "finished_without_operator_stop"):
                allowed.add(f"{statscharts.percent(g[part]['count'], g[part]['denominator'])}%")
            allowed |= {f"{g['answers']['answers_per_run']:.2f}", f"{g['friction_events_per_run']['per_run']:.2f}"}
            if g["cost_usd"]["median"] is not None:
                allowed.add(f"${g['cost_usd']['median']:.2f}")
            if g["running_time_s"]["median"] is not None:
                allowed.add(statscharts._duration(g["running_time_s"]["median"]))
    for svg in svgs(markup):
        for t in texts(svg):
            if t[4] not in ("t", "tin"):
                continue
            if re.fullmatch(r"\d+", t[0]):
                assert t[0] in ints, t
            elif re.search(r"\d", t[0]) and not re.fullmatch(r"(All runs|Last 20 runs|Engine [\d.]+), \d+ (runs|answers)", t[0]):
                assert t[0] in allowed, t
    # every number of a heat cell is a count or a percent of the data
    for cls, title, shown in heat_cells(markup):
        if shown:
            assert shown.endswith("%") or "/" in shown


# RSC-AC8: colours ------------------------------------------------------------------------------------------------------


def luminance(hex_: str) -> float:
    h = hex_.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    lin = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


MODES = ("light", "dark", "forced")


def test_every_colour_a_chart_uses_is_a_token_defined_for_light_and_dark_and_both_dark_mechanisms_agree(page: tuple[dict[str, Any], str]) -> None:
    # RSC-AC8
    _, markup = page
    classes = {c for m in re.findall(r'class="([^"]+)"', markup[markup.index('id="stats-visual"'):markup.index('id="stats-charts"')]) for c in m.split()}
    rules = statspreview.class_rules(CSS)
    heat = re.findall(r"^\.stats-page \.(hm-[\w]+) \{([^}]*)\}", CSS, re.MULTILINE)
    used = {c for c in classes if c in rules}
    assert {"t", "t2", "tin", "f1", "f2", "f3", "f4", "f5", "k1", "hollow", "pt", "grid", "axis"} <= used
    held = {mode: statspreview.tokens(CSS, mode) for mode in MODES}
    chart_tokens = [k for k in held["light"] if k.startswith(("hm-", "ch-", "a-"))]
    assert chart_tokens
    for name in chart_tokens:
        assert held["dark"][name] == held["forced"][name], name
    refs = set()
    for props in list(rules.values()) + [dict(re.findall(r"([\w-]+):\s*([^;]+);", body)) for _, body in heat]:
        for value in props.values():
            refs |= set(re.findall(r"var\(--([\w-]+)\)", value))
    refs.discard("sans")
    assert refs
    for mode in MODES:
        for ref in refs:
            assert re.fullmatch(r"#[0-9a-f]{6}", statspreview.resolve(f"var(--{ref})", held[mode])), (mode, ref)
    for mode in MODES:  # `light` and the dark of the media query and of the switch
        for name in chart_tokens:
            assert name in held[mode]
    for mode in ("light", "dark"):
        t = {k: statspreview.resolve(f"var(--{k})", held[mode]) for k in ("surface", "ink", "ink-2", "ch-1", "ch-2", "ch-3", "ch-4", "ch-5")}
        assert contrast(t["ink"], t["surface"]) >= 4.5 and contrast(t["ink-2"], t["surface"]) >= 4.5  # text of a chart
        assert contrast(t["surface"], t["ch-1"]) >= 4.5  # the value inside a bar
        for k in ("ch-1", "ch-2", "ch-3", "ch-4", "ch-5", "ink-2"):
            assert contrast(t[k], t["surface"]) >= 3, (mode, k)  # marks against the surface
        for i in range(5):
            fill, ink = (statspreview.resolve(f"var(--hm-{i}{s})", held[mode]) for s in ("", "-ink"))
            assert contrast(fill, ink) >= 4.5, (mode, i)
        assert contrast(t["ink"], t["surface"]) >= 4.5  # the count on a hatched cell
        tints = [luminance(statspreview.resolve(f"var(--hm-{i})", held[mode])) for i in range(5)]
        assert tints == sorted(tints) or tints == sorted(tints, reverse=True)  # one scale in one direction


def test_no_chart_names_a_colour_itself_and_the_standalone_files_carry_resolved_hex(page: tuple[dict[str, Any], str]) -> None:
    # RSC-AC8
    _, markup = page
    visual = markup[markup.index('id="stats-visual"'):markup.index('id="stats-charts"')]
    assert not re.search(r"#[0-9a-fA-F]{3,8}\b|\brgba?\(|\bhsla?\(|style=", visual)
    assert "<script" not in visual and "http" not in visual
    one = statspreview.standalone(re.findall(r"<svg\b.*?</svg>", visual, re.DOTALL)[0], CSS, "#ffffff")
    ET.fromstring(one)
    assert "var(" not in one and re.search(r"\.f2 \{ fill: #[0-9a-f]{6}", one)
