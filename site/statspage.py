"""The run statistics page of the site: read the committed data file and render the page's content.

`load` reads `site/data/run-stats.json` and refuses a file the page cannot show, with one line that names the file
and the fault. `render` turns the loaded data into the content of `<main>` for `site/stats/index.html`. Both use the
standard library only, the network and no run store; the same data always gives the same string.

The page holds the five figures of all runs and of the last 20 runs, the table of the five figures of each engine
version, and the friction by step and kind of every group, each in a table with its legend and links.

Spec: `plugins/tempergraph/docs/specs/run-statistics-page.spec.md` (RSP).
"""

from __future__ import annotations

import html
import json
import math
from pathlib import Path
from statistics import NormalDist
from typing import Any

import statscharts

FILE = "data/run-stats.json"
FORMAT = "tempergraph-run-stats"
VERSION = 2
THRESHOLD = 10  # RSP-B4: a group of fewer runs shows counts only
Z = NormalDist().inv_cdf(0.95)  # RSP-B5: the 90% Wilson score interval

GROUPS = (("all_runs", "All runs"), ("last_20_runs", "Last 20 runs"))
EXIT_KEYS = (
    ("finished", "Finished"),
    ("stopped", "Stopped by an operator"),
    ("paused", "Paused, waiting for an answer"),
    ("ended_on_budget_or_failure", "Ended on a spent budget or a failure"),
    ("other", "Other"),
)


class StatsError(Exception):
    """The data file cannot be shown; the message names the file and the fault."""


def _fault(what: str) -> StatsError:
    return StatsError(f"{FILE}: {what}")


def _lack(path: str) -> StatsError:
    return _fault(f"lacks field {path}")


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_num(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _get(node: Any, path: str, key: str, kind: str) -> Any:
    """`node[key]` when it exists with the kind (`int`, `num`, `num?` for a number or null, `str`, `dict`, `list`)."""
    here = f"{path}.{key}" if path else key
    if not isinstance(node, dict) or key not in node:
        raise _lack(here)
    value = node[key]
    ok = {
        "int": _is_int(value),
        "num": _is_num(value),
        "num?": value is None or _is_num(value),
        "str": isinstance(value, str) and value != "",
        "dict": isinstance(value, dict),
        "list": isinstance(value, list),
    }[kind]
    if not ok:
        raise _lack(here)
    return value


def _check_friction(group: Any, path: str) -> None:
    """The friction of a shown group: every step an object of kinds, every kind a cell of whole counts (RSP-B24, RSP-B25)."""
    steps = _get(group, path, "friction", "dict")
    for step in steps:
        kinds = _get(steps, f"{path}.friction", step, "dict")
        for kind in kinds:
            cell = _get(kinds, f"{path}.friction.{step}", kind, "dict")
            for key in ("denominator", "events", "runs"):
                _get(cell, f"{path}.friction.{step}.{kind}", key, "int")


def _check_group(group: Any, path: str, *, window: bool = True) -> None:
    """The fields the page shows of a group: the five figures and the friction of every shown group, and the machines
    and the period of the two windows (RSP-B3 to RSP-B8, RSP-B15, RSP-B22, RSP-B24, RSP-B28)."""
    runs = _get(group, path, "runs", "int")
    if window:
        _get(group, path, "machines", "int")
        period = _get(group, path, "period", "dict")
        _get(period, f"{path}.period", "start", "str")
        _get(period, f"{path}.period", "end", "str")
    last = _get(group, path, "by_last_exit", "dict")
    for key, _ in EXIT_KEYS:
        _get(last, f"{path}.by_last_exit", key, "int")
    answers = _get(group, path, "answers", "dict")
    causes = _get(answers, f"{path}.answers", "by_cause", "dict")
    for cause, entry in causes.items():
        for key in ("count", "denominator", "answers"):
            _get(entry, f"{path}.answers.by_cause.{cause}", key, "int")
    _get(answers, f"{path}.answers", "answers_total", "int")
    for field in ("by_decision", "by_step"):
        for name, entry in _get(answers, f"{path}.answers", field, "dict").items():
            for key in ("count", "denominator", "answers"):
                _get(entry, f"{path}.answers.{field}.{name}", key, "int")
    for name in ("finished_without_operator_stop", "no_operator_answer"):
        part = _get(group, path, name, "dict")
        _get(part, f"{path}.{name}", "count", "int")
        _get(part, f"{path}.{name}", "denominator", "int")
    friction = _get(group, path, "friction_events_per_run", "dict")
    _get(friction, f"{path}.friction_events_per_run", "events", "int")
    _get(friction, f"{path}.friction_events_per_run", "kinds_summed", "list")
    for name in ("cost_usd", "running_time_s"):
        part = _get(group, path, name, "dict")
        _get(part, f"{path}.{name}", "measured", "int")
        _get(part, f"{path}.{name}", "denominator", "int")
    _check_friction(group, path)
    if runs >= THRESHOLD:
        _get(answers, f"{path}.answers", "answers_per_run", "num?")
        _get(friction, f"{path}.friction_events_per_run", "per_run", "num?")
        for name in ("cost_usd", "running_time_s"):
            for key in ("mean", "median"):
                _get(group[name], f"{path}.{name}", key, "num?")


def check(data: Any) -> None:
    """Raise `StatsError` for data the page cannot show."""
    form = _get(data, "", "format", "dict")
    name = _get(form, "format", "name", "str")
    version = _get(form, "format", "version", "int")
    if (name, version) != (FORMAT, VERSION):
        raise _fault(f"has format {name} version {version}, the page reads {FORMAT} version {VERSION}")
    _get(_get(data, "", "source", "dict"), "source", "commit", "str")
    order = _get(data, "", "version_order", "dict")
    groups = _get(data, "", "groups", "dict")
    for key, _ in GROUPS:
        _check_group(_get(groups, "groups", key, "dict"), f"groups.{key}")
    for kind in ("engine_versions", "workflow_versions"):
        listed = _get(order, "version_order", kind, "list")
        held = _get(groups, "groups", kind, "dict")
        for version_name in listed:
            if not isinstance(version_name, str):
                raise _lack(f"version_order.{kind}")
            _get(_get(held, f"groups.{kind}", version_name, "dict"), f"groups.{kind}.{version_name}", "runs", "int")
        for version_name in held:
            if version_name not in listed:
                raise _lack(f"version_order.{kind}.{version_name}")
    for version_name in order["engine_versions"]:
        _check_group(groups["engine_versions"][version_name], f"groups.engine_versions.{version_name}", window=False)
    for version_name in order["workflow_versions"]:
        _check_group(groups["workflow_versions"][version_name], f"groups.workflow_versions.{version_name}", window=False)


def load(path: Path) -> dict[str, Any]:
    """Read and check the data file; raise `StatsError` with a message that names the file and the fault."""
    try:
        raw = path.read_text(encoding="utf-8")
    except OSError:
        raise _fault("is missing") from None
    try:
        data = json.loads(raw)
    except ValueError:
        raise _fault("is not valid JSON") from None
    check(data)
    assert isinstance(data, dict)
    return data


# Numbers ----------------------------------------------------------------------------------------------------------


def _percent(count: int, den: int) -> int:
    """A share as a whole percent, half up."""
    return (200 * count + den) // (2 * den)


def wilson(count: int, den: int) -> tuple[int, int]:
    """The 90% Wilson score interval of `count` in `den`, as whole percents."""
    p = count / den
    scale = 1 + Z * Z / den
    centre = (p + Z * Z / (2 * den)) / scale
    half = Z * math.sqrt(p * (1 - p) / den + Z * Z / (4 * den * den)) / scale
    return math.floor((centre - half) * 100 + 0.5), math.floor((centre + half) * 100 + 0.5)


def _money(value: float) -> str:
    return f"${value:.2f}"


def _duration(seconds: float) -> str:
    hours, minutes = divmod(round(seconds / 60), 60)
    return f"{hours} h {minutes:02d} min"


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _e(value: Any) -> str:
    return html.escape(str(value))


# The five figures (RSP-B2 to RSP-B8) --------------------------------------------------------------------------------
# Each takes a group and returns the lines of its tile; the markup follows the group's runs and nothing else.


def _share(part: dict[str, Any], big: bool) -> list[str]:
    count, den = part["count"], part["denominator"]
    lines = [f'<p class="num">{count} <small>of {den} runs</small></p>']
    if big and den > 0:
        low, high = wilson(count, den)
        lines.append(f'<p class="what">{_percent(count, den)}% of runs, 90% interval {low}% to {high}%</p>')
    return lines


def _finished(group: dict[str, Any], big: bool) -> list[str]:
    return _share(group["finished_without_operator_stop"], big)


def _no_answer(group: dict[str, Any], big: bool) -> list[str]:
    return _share(group["no_operator_answer"], big)


def _per_run(value: float | None, what: str) -> str:
    if value is None:
        return f'<p class="what">{what} per run is not measured</p>'
    return f'<p class="what">{value:.2f} {what} per run</p>'


def _answers(group: dict[str, Any], big: bool) -> list[str]:
    lines = [f'<p class="num">{group["answers"]["answers_total"]} <small>answers in {group["runs"]} runs</small></p>']
    if big:
        lines.append(_per_run(group["answers"]["answers_per_run"], "answers"))
    return lines


def _kind(kind: str) -> str:
    """A friction kind of the file in the site's plain wording; a kind the page does not know is shown as the file has it."""
    if kind == "retries":
        return "retries"
    if kind == "command_killed":
        return "killed commands"
    if kind.startswith("loops:"):
        return f"loops in {kind[6:]}"
    return kind


def _friction(group: dict[str, Any], big: bool) -> list[str]:
    part = group["friction_events_per_run"]
    lines = [f'<p class="num">{part["events"]} <small>events in {group["runs"]} runs</small></p>']
    if big:
        lines.append(_per_run(part["per_run"], "friction events"))
    kinds = ", ".join(_e(_kind(k)) for k in part["kinds_summed"])
    lines.append(f'<p class="what">Kinds summed: {kinds or "none"}</p>')
    return lines


def _measured(group: dict[str, Any], big: bool) -> list[str]:
    lines: list[str] = []
    for key, what, label, show in (
        ("cost_usd", "cost", "Cost", _money),
        ("running_time_s", "running time", "Running time", _duration),
    ):
        part = group[key]
        lines.append(f'<p class="num">{part["measured"]} <small>of {part["denominator"]} runs with a measured {what}</small></p>')
        if big:
            if part["mean"] is None or part["median"] is None:
                lines.append(f'<p class="what">{label} is not measured</p>')
            else:
                lines.append(f'<p class="what">{label} per run: mean {show(part["mean"])}, median {show(part["median"])}</p>')
    return lines


FIGURES = (
    ("finished", "Finished without an operator's stop",
     "Runs whose last segment ended with the work done and no operator's stop.", _finished),
    ("no-answer", "Runs with no operator answer",
     "Runs in which no operator answered a pause.", _no_answer),
    ("answers", "Operator answers",
     "Answers given at pauses, in total over the runs of the group.", _answers),
    ("friction", "Friction events",
     "Retries, loops and killed commands, in total over the runs of the group.", _friction),
    ("cost-time", "Cost and running time",
     "Runs whose cost was measured and runs whose running time was measured.", _measured),
)


def _tile(label: str, lines: list[str]) -> str:
    return f'<div class="stat">\n<p class="group">{label}</p>\n' + "\n".join(lines) + "\n</div>"


def _figure_block(slug: str, title: str, about: str, make: Any, data: dict[str, Any]) -> str:
    tiles = []
    for key, label in GROUPS:
        group = data["groups"][key]
        tiles.append(_tile(label, make(group, group["runs"] >= THRESHOLD)))
    return (f'<article class="figure-block" aria-labelledby="fig-{slug}">\n<h3 id="fig-{slug}">{title}</h3>\n'
            f'<p class="about">{about}</p>\n<div class="pair">\n' + "\n".join(tiles) + "\n</div>\n</article>")


# The headline row (RSP-B35) -------------------------------------------------------------------------------------------


def _glance(data: dict[str, Any]) -> str:
    """Five plain figures of all runs, each with its denominator; a rate and a median only from 10 runs."""
    group = data["groups"]["all_runs"]
    big = group["runs"] >= THRESHOLD
    period = group["period"]
    tiles = [
        _tile("Runs measured", [
            f'<p class="num">{group["runs"]} <small>runs</small></p>',
            f'<p class="what">on {_plural(group["machines"], "machine", "machines")}, '
            f'{_e(period["start"][:10])} to {_e(period["end"][:10])}</p>']),
        _tile("Runs with no operator answer", _share(group["no_operator_answer"], big)),
        _tile("Operator answers per run", _answers(group, big)),
    ]
    for key, label, show in (("cost_usd", "Cost of a run", _money), ("running_time_s", "Running time of a run", _duration)):
        part = group[key]
        lines = [f'<p class="num">{part["measured"]} <small>of {part["denominator"]} runs measured</small></p>']
        if big:
            median = part["median"]
            lines.append(f'<p class="what">{"not measured" if median is None else f"median {show(median)}"}</p>')
        tiles.append(_tile(label, lines))
    return (
        '<h2 id="stats-glance">At a glance</h2>\n'
        '<p class="about">Five plain figures for all runs, each with the number of runs it covers. A share, an '
        "average per run or a median shows from 10 runs; a cost or a running time covers only the runs where it was "
        "measured. They say what these runs needed, not what a run of your own would need.</p>\n"
        '<div class="glance">\n' + "\n".join(tiles) + "\n</div>"
    )


# The disclaimer and the first section (RSP-B1, RSP-B11 to RSP-B15) -----------------------------------------------------


def _disclaimer(data: dict[str, Any]) -> str:
    groups = data["groups"]
    everything = groups["all_runs"]
    lines = [
        '<div class="disclaimer">',
        ("<p><strong>These figures are real and demonstrative.</strong> They are computed from the published run rows of "
         "this project's own development runs: a small sample from one project, shown to make visible how much "
         "supervision the runs needed, not a benchmark.</p>"),
        (f"<p>All runs: {_plural(everything['runs'], 'run', 'runs')} on "
         f"{_plural(everything['machines'], 'machine', 'machines')}. Runs of each version:</p>"),
    ]
    for kind, name in (("engine_versions", "Engine"), ("workflow_versions", "Workflow")):
        lines.append("<ul>")
        for version in data["version_order"][kind]:
            lines.append(f"<li>{name} {_e(version)}: {_plural(groups[kind][version]['runs'], 'run', 'runs')}</li>")
        lines.append("</ul>")
    lines.append(
        "<p>An orchestrating agent, not a person, answered the pauses of these runs, so human in the loop is "
        "measured as operator answers.</p>"
    )
    lines.append("</div>")
    return "\n".join(lines)


def _not_measured() -> str:
    return (
        '<h2>Not measured yet</h2>\n<ul class="not-measured">\n'
        "<li><strong>Hand fixes at landing</strong>: changes a person makes by hand when a run's work is merged "
        "are not recorded in any run row, so nothing counts them.</li>\n"
        "<li><strong>A person's share of answers</strong>: an orchestrating agent answered the pauses, so no run row "
        "holds an answer that a person gave.</li>\n"
        "<li><strong>Lines changed</strong>: no run row records how many lines of the repository a run changed.</li>\n"
        "</ul>"
    )


def _source(data: dict[str, Any]) -> str:
    period = data["groups"]["all_runs"]["period"]

    def when(stamp: str) -> str:
        return f'<time datetime="{_e(stamp)}">{_e(stamp[:10])}</time>'

    return (f'<p class="source">Built from the run rows at commit <code>{_e(data["source"]["commit"])}</code> of the '
            f'statistics branch. All runs span {when(period["start"])} to {when(period["end"])}.</p>')


# The charts (RSP-B16, RSP-B17) --------------------------------------------------------------------------------------


def _bar(label: str, count: int, den: int) -> str:
    return (f'<li><span class="label">{label}</span> <span class="track" style="--n:{count};--d:{max(den, 1)}"></span> '
            f'<span class="value">{count} of {den}</span></li>')


def _chart(slug: str, title: str, about: str, lists: list[str], table: str) -> str:
    return (f'<figure class="chart" aria-labelledby="chart-{slug}">\n<figcaption id="chart-{slug}"><strong>{title}</strong> '
            f"{about}</figcaption>\n" + "\n".join(lists) + "\n</figure>\n" + table)


def _table(caption: str, heads: list[str], rows: list[tuple[str, list[str]]]) -> str:
    head = "".join(f'<th scope="col">{h}</th>' for h in heads)
    body = "\n".join(f'<tr><th scope="row">{label}</th>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
                     for label, cells in rows)
    return (f"<table>\n<caption>{caption}</caption>\n<thead><tr>{head}</tr></thead>\n<tbody>\n{body}\n</tbody>\n</table>")


def _exit_chart(data: dict[str, Any]) -> str:
    lists = []
    rows: list[tuple[str, list[str]]] = [(label, []) for _, label in EXIT_KEYS]
    for key, name in GROUPS:
        group = data["groups"][key]
        bars = []
        for i, (field, label) in enumerate(EXIT_KEYS):
            count = group["by_last_exit"][field]
            bars.append(_bar(label, count, group["runs"]))
            rows[i][1].append(f"{count} of {group['runs']}")
        lists.append(f'<div class="chart-group">\n<p class="group">{name}</p>\n<ul class="stats-bars">\n' + "\n".join(bars)
                     + "\n</ul>\n</div>")
    table = _table("Runs by how their last segment ended", ["Last segment ended"] + [n for _, n in GROUPS], rows)
    return _chart("exit", "Runs by how their last segment ended.",
                  "Each bar is a count of runs against the runs of its group. "
                  "\"Finished\" counts every run whose last segment ended with the work done, including a run that had "
                  "an operator's stop earlier. The headline \"Finished without an operator's stop\" leaves those runs out, "
                  "so it can be lower.",
                  lists, table)


def _answers_chart(data: dict[str, Any], field: str, slug: str, title: str, about: str, head: str, name_of: Any) -> str:
    """Runs by the cause, decision or step of an operator answer (RSP-B16, RSP-B17, RSP-B35)."""
    names = sorted({c for key, _ in GROUPS for c in data["groups"][key]["answers"][field]})
    lists = []
    cells: dict[str, list[str]] = {c: [] for c in names}
    for key, group_name in GROUPS:
        group = data["groups"][key]
        held = group["answers"][field]
        bars = []
        for name in names:
            entry = held.get(name, {"count": 0, "denominator": group["runs"], "answers": 0})
            bars.append(_bar(_e(name_of(name)), entry["count"], entry["denominator"]))
            cells[name] += [f"{entry['count']} of {entry['denominator']}", str(entry["answers"])]
        lists.append(f'<div class="chart-group">\n<p class="group">{group_name}</p>\n<ul class="stats-bars">\n' + "\n".join(bars)
                     + "\n</ul>\n</div>")
    heads = [head]
    for _, group_name in GROUPS:
        heads += [f"{group_name}: runs", f"{group_name}: answers"]
    rows = [(_e(name_of(c)), cells[c]) for c in names]
    table = _table(f"Runs by the {slug} of an operator answer, with the answers of each {slug}", heads, rows)
    return _chart(slug, f"Runs by the {slug} of an operator answer.", about, lists, table)


def _decision(name: str) -> str:
    """What the operator chose, in the site's words; a decision the page has no words for is shown as the file has it."""
    if name.startswith("back:"):
        return f"sent back to {name[5:]}"
    return name


def _cause_chart(data: dict[str, Any]) -> str:
    return _answers_chart(data, "by_cause", "cause", "", "Each bar is a count of runs with an answer of that cause against the runs of its group; causes are in name order.",
                          "Cause", lambda n: n)


def _decision_chart(data: dict[str, Any]) -> str:
    return _answers_chart(
        data, "by_decision", "decision", "",
        "Each bar is a count of runs with an answer of that decision against the runs of its group. The decision is what the "
        "operator chose at a pause, such as proceeding, retrying or sending the run back to an earlier step, so the bars "
        "show how much of the operator's work was a plain retry and how much was a choice about the work. They do not "
        "show whether the choice was right.", "Decision", _decision)


def _step_chart(data: dict[str, Any]) -> str:
    return _answers_chart(
        data, "by_step", "step", "",
        "Each bar is a count of runs with an answer given at that step against the runs of its group. It shows where "
        "runs paused for an operator, not how the steps compare.", "Step", lambda n: n)


# The trend by version (RSP-B36, RSP-B37) -------------------------------------------------------------------------------


def _version_bar(version: str, group: dict[str, Any]) -> str:
    part = group["no_operator_answer"]
    value = f'{part["count"]} of {part["denominator"]}'
    label = f'{_e(version)} <small>{_plural(group["runs"], "run", "runs")}</small>'
    if group["runs"] < THRESHOLD:
        return (f'<li><span class="label">{label}</span> <span class="note">counts only</span> '
                f'<span class="value">{value}</span></li>')
    return _bar(label, part["count"], part["denominator"])


def _trend_cells(group: dict[str, Any]) -> list[str]:
    big = group["runs"] >= THRESHOLD
    part = group["no_operator_answer"]
    cells = [str(group["runs"])]
    share = f'{part["count"]} of {part["denominator"]}'
    cells.append(f"{share}, {_percent(part['count'], part['denominator'])}%" if big and part["denominator"] else share)
    answers = group["answers"]
    per = answers["answers_per_run"]
    cells.append(f"{answers['answers_total']} in {group['runs']} runs" + (f", {per:.2f} per run" if big and per is not None else ""))
    for key, show in (("cost_usd", _money), ("running_time_s", _duration)):
        part = group[key]
        text = f"{part['measured']} of {part['denominator']} measured"
        if big and part["median"] is not None:
            text += f", median {show(part['median'])}"
        cells.append(text)
    last = group["by_last_exit"]
    cells.append(", ".join(f"{word} {last[key]}" for key, word in (("finished", "finished"), ("paused", "paused"),
                                                                 ("stopped", "stopped"), ("ended_on_budget_or_failure", "failed"),
                                                                 ("other", "other"))))
    return cells


def _trend_block(data: dict[str, Any], kind: str, name: str) -> str:
    order = sorted(data["groups"][kind], key=_version_key)
    bars = "\n".join(_version_bar(v, data["groups"][kind][v]) for v in order)
    rows = [(f"{_e(v)}", _trend_cells(data["groups"][kind][v])) for v in order]
    heads = [f"{name} version", "Runs", "Runs with no operator answer", "Operator answers", "Cost", "Running time",
             "Last segment ended"]
    table = _table(f"The figures of each {name.lower()} version in version order, oldest first", heads, rows)
    slug = name.lower()
    return _chart(f"trend-{slug}", f"Runs with no operator answer for each {slug} version.",
                  "Each bar is a count of runs against the runs of its version, in version order, oldest first. "
                  "A version of fewer than 10 runs shows its counts and no bar.",
                  [f'<ul class="stats-bars">\n{bars}\n</ul>'], table)


def _trend_section(data: dict[str, Any]) -> str:
    return (
        '<section class="stats-page" aria-labelledby="stats-trend">\n<div class="wrap">\n'
        '<h2 id="stats-trend">The figures by version</h2>\n'
        '<p class="about">The same figures for each version, oldest first, so a rise and a fall both show. A version '
        "of fewer than 10 runs shows counts only. Versions changed together and the tasks of the runs differ, so a row "
        "tells what the runs of that version needed and not what the version caused.</p>\n"
        f"{_trend_block(data, 'engine_versions', 'Engine')}\n{_trend_block(data, 'workflow_versions', 'Workflow')}\n"
        "</div>\n</section>\n"
    )


# The five figures for each engine version (RSP-B28, RSP-B29, RSP-B34) -------------------------------------------------


def _version_key(version: str) -> tuple[tuple[int, int, str], ...]:
    """Oldest first: the numeric parts of a version compare as numbers, any other part as text."""
    return tuple((0, int(part), "") if part.isdigit() else (1, 0, part) for part in version.split("."))


def _engine_versions(data: dict[str, Any]) -> list[str]:
    return sorted(data["groups"]["engine_versions"], key=_version_key)


def _versions_table(data: dict[str, Any]) -> str:
    """One row for each engine version; a cell holds the lines of the figure for the version's own runs."""
    heads = "".join(f'<th scope="col">{title}</th>' for _, title, _, _ in FIGURES)
    body = []
    for version in _engine_versions(data):
        group = data["groups"]["engine_versions"][version]
        big = group["runs"] >= THRESHOLD
        cells = "".join("<td>\n" + "\n".join(make(group, big)) + "\n</td>" for _, _, _, make in FIGURES)
        body.append(f'<tr><th scope="row">{_e(version)} <small>{_plural(group["runs"], "run", "runs")}</small></th>{cells}</tr>')
    return ("<table>\n<caption>The five figures for each engine version, oldest version first</caption>\n"
            f'<thead><tr><th scope="col">Engine version</th>{heads}</tr></thead>\n<tbody>\n' + "\n".join(body)
            + "\n</tbody>\n</table>")


def _versions_section(data: dict[str, Any]) -> str:
    return (
        '<section class="stats-page" aria-labelledby="stats-versions">\n<div class="wrap">\n'
        '<h2 id="stats-versions">The five figures for each engine version</h2>\n'
        '<p class="about">Each row holds the five figures for the runs counted under that engine version. '
        "A version of fewer than 10 runs shows counts only, with no rate, no interval and no per-run value. "
        "The rows stand in version order and no row is ranked against another. Engine versions and workflow versions "
        "changed together and the tasks of the runs differ, so a row tells what the runs of that version did and not "
        "what the version caused, and the rows show no trend.</p>\n"
        f"{_versions_table(data)}\n</div>\n</section>\n"
    )


# Friction by step and kind (RSP-B24 to RSP-B27, RSP-B30 to RSP-B32) ---------------------------------------------------


def _heat(share: int) -> int:
    """The step of the tint of a whole percent: 0 to 9, 10 to 24, 25 to 49, 50 to 100."""
    return 1 if share < 10 else 2 if share < 25 else 3 if share < 50 else 4


def _friction_cell(cell: dict[str, Any] | None) -> str:
    if cell is None:
        return '<td class="none">no counter</td>'
    runs, den = cell["runs"], cell["denominator"]
    counts = (f'<span class="count">{runs} of {den} runs</span> '
              f'<span class="events">{_plural(cell["events"], "event", "events")}</span>')
    if den < THRESHOLD:
        return f"<td>{counts}</td>"
    share = _percent(runs, den)
    return f'<td class="heat-{_heat(share)}">{counts} <span class="share">{share}%</span></td>'


def _friction_table(label: str, group: dict[str, Any]) -> str:
    friction = group["friction"]
    steps = sorted(friction)
    caption = f"{label}: {_plural(group['runs'], 'run', 'runs')}"
    if not steps:
        return (f"<table>\n<caption>{caption}</caption>\n<tbody>\n"
                "<tr><td>No friction counters in this group</td></tr>\n</tbody>\n</table>")
    kinds = sorted({kind for step in steps for kind in friction[step]})
    heads = '<th scope="col">Step</th>' + "".join(f'<th scope="col">{_e(_kind(k))}</th>' for k in kinds)
    body = "\n".join(
        f'<tr><th scope="row">{_e(step)}</th>' + "".join(_friction_cell(friction[step].get(k)) for k in kinds) + "</tr>"
        for step in steps
    )
    return f"<table>\n<caption>{caption}</caption>\n<thead><tr>{heads}</tr></thead>\n<tbody>\n{body}\n</tbody>\n</table>"


def _legend(kinds: list[str]) -> str:
    """What each kind that the page names in words counts (budgets and failures, killed commands)."""
    items = []
    for kind in kinds:
        if kind == "retries":
            what = "a step ran again after a failed check, a failed step, an engine timeout or a stall"
        elif kind == "command_killed":
            what = "a command was killed and a retry ran it again on its own"
        elif kind.startswith("loops:"):
            what = f"the run was sent back to {_e(kind[6:])} by a route, an upstream claim or an attribution"
        else:
            continue
        items.append(f"<li><strong>{_e(_kind(kind))}</strong>: {what}.</li>")
    return '<ul class="legend">\n' + "\n".join(items) + "\n</ul>"


def _friction_section(data: dict[str, Any]) -> str:
    groups = [("all-runs", "All runs", data["groups"]["all_runs"]),
              ("last-20-runs", "Last 20 runs", data["groups"]["last_20_runs"])]
    for version in _engine_versions(data):
        groups.append((f"engine-{_e(version)}", f"Engine {_e(version)}", data["groups"]["engine_versions"][version]))
    kinds = sorted({k for _, _, g in groups for step in g["friction"].values() for k in step})
    links = "\n".join(f'<li><a href="#friction-{slug}">{label}</a></li>' for slug, label, _ in groups)
    tables = "\n".join(
        f'<h3 id="friction-{slug}">{label}: friction by step and kind</h3>\n{_friction_table(label, g)}'
        for slug, label, g in groups
    )
    return (
        '<section class="stats-page" aria-labelledby="stats-friction">\n<div class="wrap">\n'
        '<h2 id="stats-friction">Friction by step and kind</h2>\n'
        '<p class="about">Each cell shows the runs that had an event of its kind against the runs that reached the '
        "step, and the events of the cell. A run with events of several kinds counts in the cell of each kind, so the "
        "cells of a row do not add up and no table has a total. Where 10 runs or more reached a step, a cell also "
        "shows the share of those runs as a whole percent and a tint in four steps (0 to 9, 10 to 24, 25 to 49 and "
        "50 to 100 percent); where fewer reached it, a cell shows counts only. A cell with no number has no counter "
        "for that step and kind.</p>\n"
        f"{_legend(kinds)}\n"
        f'<ul class="friction-links">\n{links}\n</ul>\n{tables}\n</div>\n</section>\n'
    )


# The visual section (RSC-B1 to RSC-B6) ---------------------------------------------------------------------------------


def _vis(slug: str, title: str, about: str, body: str, table: str) -> str:
    return (f'<div class="vis" id="vis-{slug}">\n<h3>{title}</h3>\n<p class="about">{about}</p>\n{body}\n'
            f'<p class="views">Table view: <a href="#{table}">the same figures in a table</a>.</p>\n</div>')


def _heat_block(data: dict[str, Any]) -> str:
    groups = [("All runs", data["groups"]["all_runs"]), ("Last 20 runs", data["groups"]["last_20_runs"])]
    big = [v for v in data["version_order"]["engine_versions"] if data["groups"]["engine_versions"][v]["runs"] >= THRESHOLD]
    if big:
        groups.append((f"Engine {big[-1]}", data["groups"]["engine_versions"][big[-1]]))
    steps = sorted({s for _, g in groups for s in g["friction"]}, key=statscharts.step_rank)
    kinds = sorted({k for _, g in groups for st in g["friction"].values() for k in st}, key=statscharts.kind_rank)
    maps = "\n".join(statscharts.heat_map(label, g, steps, kinds, _kind) for label, g in groups)
    return _vis("heat", "Where friction falls: steps by kinds",
                "Each cell is the share of the runs that reached a step and had an event of a kind, in one of five tints of one "
                "colour, darker for a larger share. A cell of a step that fewer than 10 runs reached is hatched and shows its "
                "counts, never a tint. Steps stand in the order the workflow runs them. The table view holds every count.",
                f'{statscharts.heat_legend()}\n<div class="vis-grid wide">\n{maps}\n</div>', "stats-friction")


def _ended_block(data: dict[str, Any]) -> str:
    names = [word for _, word in statscharts.ENDED]
    svg = statscharts.stacked_chart("ended", "How runs ended", statscharts.ended_rows(data), names)
    return _vis("ended", "How runs ended",
                "One bar for each group, its segments the runs by how their last segment ended; the number under a segment is "
                "its runs, and each kind of ending has its own pattern as well as its own colour. A version of fewer than 10 "
                "runs has no bar here; its counts stand in the table view.", f'<div class="vis-grid">{svg}</div>', "chart-exit")


def _mix_block(data: dict[str, Any]) -> str:
    names = [word for _, word in statscharts.MIX]
    svg = statscharts.stacked_chart("mix", "Decision mix of operator answers", statscharts.mix_rows(data), names)
    return _vis("mix", "Decision mix",
                "The operator answers by what the operator chose: proceed, retry, send the run back to an earlier step, or stop. "
                "A bar is the answers of its group, so its segments add up to the answers.", f'<div class="vis-grid">{svg}</div>', "chart-decision")


def _answers_bars(data: dict[str, Any]) -> str:
    charts = []
    for field, word, slug in (("by_step", "step", "step"), ("by_cause", "cause", "cause")):
        for key, label in GROUPS:
            group = data["groups"][key]
            items = [(name, entry["answers"]) for name, entry in group["answers"][field].items() if entry["answers"] > 0]
            total = f'{group["answers"]["answers_total"]} answers in {group["runs"]} runs'
            svg = statscharts.bars_chart(f"{slug}-{key}", f"Operator answers by {word}, {label.lower()}", items, total)
            charts.append(f'<div class="vis-card"><h4>By {word}, {label.lower()} <small>{total}</small></h4>{svg}</div>')
    return _vis("answers", "Operator answers by step and by cause",
                "Each bar is the number of operator answers given at a step or for a cause, the largest first. The file holds "
                "no count of a step and a cause together, so the two are shown apart.", f'<div class="vis-grid">{"".join(charts)}</div>', "chart-step")


CAVEAT = "Versions changed together and the tasks of the runs differ, so this tells what the runs of a version needed and not what the version caused."


def _per_version_block(data: dict[str, Any], kind: str, name: str) -> str:
    versions = list(data["version_order"][kind])
    groups = data["groups"][kind]
    slug = name.lower()
    cards = []
    for metric in statscharts.METRICS:
        svg, sentence = statscharts.version_chart(f"v-{slug}-{metric[0]}", slug, versions, groups, metric)
        cards.append(f'<div class="vis-card"><h4>{metric[1]}</h4>{svg}<p class="sentence">{_e(sentence)}</p></div>')
    return (f'<h3 id="vis-version-{slug}">{name} versions, metric by metric</h3>\n'
            f'<div class="vis-grid">{"".join(cards)}</div>')


def _versions_visual(data: dict[str, Any]) -> str:
    return (
        '<div class="vis" id="vis-versions">\n<h2 id="stats-visual-versions">How each figure changed from version to version</h2>\n'
        '<p class="about">One small chart for each figure, with the versions oldest first along the same axis in every chart. '
        "A version of 10 runs or more has a point, and a share has its 90% interval as a whisker; a version of fewer than 10 "
        "runs has a hollow marker on the baseline with its count of runs and no figure. A line joins two versions that both have a "
        "point, dashed across a gap. Axes start at zero. " + CAVEAT + "</p>\n"
        f'{statscharts.version_key()}\n{_per_version_block(data, "engine_versions", "Engine")}\n'
        f'{_per_version_block(data, "workflow_versions", "Workflow")}\n'
        '<p class="views">Table view: <a href="#stats-trend">the figures of each version in a table</a>.</p>\n</div>'
    )


def _visual_section(data: dict[str, Any]) -> str:
    return (
        '<section class="stats-page" aria-labelledby="stats-visual">\n<div class="wrap">\n'
        '<h2 id="stats-visual">Charts at a glance</h2>\n'
        '<p class="about">The same figures as the tables further down, drawn. Every mark is placed from the numbers of the data '
        "file; a group of fewer than 10 runs shows counts only. These are a small sample from one project.</p>\n"
        f"{_heat_block(data)}\n{_ended_block(data)}\n{_mix_block(data)}\n{_answers_bars(data)}\n{_versions_visual(data)}\n"
        "</div>\n</section>\n"
    )


def render(data: dict[str, Any]) -> str:
    """The content of `<main>` for the statistics page."""
    blocks = "\n".join(_figure_block(slug, title, about, make, data) for slug, title, about, make in FIGURES)
    return (
        '<section class="stats-page" aria-labelledby="stats-title">\n<div class="wrap">\n'
        '<h1 id="stats-title">Run statistics</h1>\n'
        f"{_disclaimer(data)}\n{_not_measured()}\n{_source(data)}\n"
        f"{_glance(data)}\n<h2>The five figures</h2>\n{blocks}\n"
        '<p class="views">Also on this page: <a href="#stats-charts">charts and tables</a>, '
        '<a href="#stats-trend">the figures by version</a>, <a href="#stats-friction">friction by step and kind</a> and '
        '<a href="#stats-versions">the five figures for each engine version</a>.</p>\n'
        "</div>\n</section>\n"
        f"{_visual_section(data)}"
        '<section class="stats-page" aria-labelledby="stats-charts">\n<div class="wrap">\n'
        '<h2 id="stats-charts">Charts and tables</h2>\n'
        f"{_exit_chart(data)}\n{_cause_chart(data)}\n{_decision_chart(data)}\n{_step_chart(data)}\n</div>\n</section>\n"
        f"{_trend_section(data)}{_versions_section(data)}{_friction_section(data)}"
    )
