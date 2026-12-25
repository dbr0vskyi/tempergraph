"""The run statistics page of the site: read the committed data file and render the page's content.

`load` reads `site/data/run-stats.json` and refuses a file the page cannot show, with one line that names the file
and the fault. `render` turns the loaded data into the content of `<main>` for `site/stats/index.html`. Both use the
standard library only, the network and no run store; the same data always gives the same string.

The page tells a visitor what the engine measures, on the project's own runs: an opening with the headline figures
of all runs and the last 20 runs, cards of where to focus, how runs end, a heat map of friction by step and kind,
where an operator steps in and what they decided, the figures release over release, an offer for the visitor's own
workflow, how the page counts, and every number in tables. Charts are HTML and CSS, coloured by the site's tokens.

Spec: `plugins/tempergraph/docs/specs/run-statistics-page.spec.md` (RSP).
"""

from __future__ import annotations

import html
import json
import math
from pathlib import Path
from statistics import NormalDist
from typing import Any

FILE = "data/run-stats.json"
FORMAT = "tempergraph-run-stats"
VERSION = 2
THRESHOLD = 10  # RSP-B4: a group of fewer runs shows counts only
Z = NormalDist().inv_cdf(0.95)  # RSP-B5: the 90% Wilson score interval

GROUPS = (("all_runs", "All runs"), ("last_20_runs", "Last 20 runs"))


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
    for key, *_ in EXIT_KEYS:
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


# Words ---------------------------------------------------------------------------------------------------------------
# The data file holds the engine's own words for steps, causes, kinds and decisions. The page says them in plain words
# and keeps the file's word beside them (RSP-B30); a word the page does not know is shown as the file has it.

STEP_ORDER = (  # the order in which the workflow runs its steps; a step it does not list follows, by name
    "triage", "discovery_short", "read_gap", "ask_owner", "discovery", "plan", "expand", "phase", "code",
    "regeneration", "independent_review", "review_verdict", "outcome",
)
STEP_WORDS = {
    "triage": "Triage", "discovery_short": "Short discovery", "read_gap": "Gap reading", "ask_owner": "Owner questions",
    "discovery": "Discovery", "plan": "Planning", "expand": "Plan expansion", "phase": "Phased coding", "code": "Coding",
    "regeneration": "Regeneration", "independent_review": "Independent review", "review_verdict": "Review verdict", "outcome": "Outcome check",
}
CAUSE_WORDS = {
    "loop_budget": "Loop limit reached",
    "retry_budget": "Retry limit reached",
    "blocked": "Step said it was blocked",
    "unresolved_gap": "Gap the run could not close",
    "input": "Question for the owner",
    "environmental": "Problem in the environment",
    "tool_access": "Tool access refused",
    "command_killed": "Command killed at its time limit",
    "no_change": "Step changed nothing",
    "check_repeat": "Check failed the same way again",
    "machine_busy": "Machine busy with another run",
    "unread_place": "Judge failed a file it had not opened",
    "block_repeat": "Same blocker came back",
    "no_place": "Judge could not say where the fault is",
    "cannot_be_met": "Criterion cannot be met as written",
    "upstream": "A dependency was not ready",
    "unparsed": "Reply could not be read",
    "outcome_no_serving_unit": "Outcome check had no step to send back to",
}
EXIT_KEYS = (
    ("finished", "Finished", "ch-1"),
    ("paused", "Paused, waiting for an answer", "ch-2"),
    ("stopped", "Stopped by an operator", "ch-4"),
    ("ended_on_budget_or_failure", "Ended on a spent budget or a failure", "ch-3"),
    ("other", "Other", "ch-5"),
)
MIX = (("proceed", "Proceed", "ch-1"), ("retry", "Retry", "ch-2"), ("back", "Send back to an earlier step", "ch-3"),
       ("stop", "Stop", "ch-4"), ("other", "Other", "ch-5"))
HEAT_WORDS = ("under 10%", "10 to 24%", "25 to 49%", "50% or more")


def _rank(order: tuple[str, ...], name: str) -> tuple[int, str]:
    return (order.index(name), name) if name in order else (len(order), name)


def step_rank(step: str) -> tuple[int, str]:
    return _rank(STEP_ORDER, step)


def kind_rank(kind: str) -> tuple[int, str]:
    if kind == "retries":
        return (0, "")
    if kind == "command_killed":
        return (1, "")
    if kind.startswith("loops:"):
        return (2 + step_rank(kind[6:])[0], kind)
    return (99, kind)


def step_word(step: str) -> str:
    return STEP_WORDS.get(step, step)


def cause_word(cause: str) -> str:
    if cause.startswith("guard:"):
        return "Independence guard: " + cause[6:].replace(":", " ").replace("_", " ")
    return CAUSE_WORDS.get(cause, cause)


def _kind(kind: str) -> str:
    """A friction kind in plain words: retries, killed commands, sent back to a step; any other as the file has it."""
    if kind == "retries":
        return "Retried"
    if kind == "command_killed":
        return "Command killed"
    if kind.startswith("loops:"):
        return f"Sent back to {step_word(kind[6:]).lower()}"
    return kind


def _decision(name: str) -> str:
    """What the operator chose, in plain words; a decision the page has no words for is shown as the file has it."""
    if name.startswith("back:"):
        return f"Send back to {step_word(name[5:]).lower()}"
    return {"proceed": "Proceed", "retry": "Retry", "stop": "Stop"}.get(name, name)


def _named(word: str, raw: str) -> str:
    """A plain word with the file's own word beside it, unless they are the same."""
    if word == raw:
        return f"<code>{_e(raw)}</code>"
    return f'{_e(word)} <code class="raw">{_e(raw)}</code>'


def _w(count: float, den: float) -> str:
    """The inline style of a bar or a segment: its length as a share of the whole (RSP-B18 keeps colours in classes)."""
    return f'style="--n:{_num(count)};--d:{_num(max(den, 1))}"'


def _num(value: float) -> str:
    return str(int(value)) if float(value).is_integer() else f"{value:.3f}".rstrip("0")


def _date(stamp: str) -> str:
    return f'<time datetime="{_e(stamp)}">{_e(stamp[:10])}</time>'


def _details(summary: str, body: str, slug: str = "") -> str:
    ident = f' id="{slug}"' if slug else ""
    return f'<details class="table-view"{ident}>\n<summary>{summary}</summary>\n{body}\n</details>'


def _table(caption: str, heads: list[str], rows: list[tuple[str, list[str]]]) -> str:
    head = "".join(f'<th scope="col">{h}</th>' for h in heads)
    body = "\n".join(f'<tr><th scope="row">{label}</th>' + "".join(f"<td>{c}</td>" for c in cells) + "</tr>"
                     for label, cells in rows)
    return (f'<div class="table-scroll"><table>\n<caption>{caption}</caption>\n<thead><tr>{head}</tr></thead>\n'
            f"<tbody>\n{body}\n</tbody>\n</table></div>")


def _section(slug: str, title: str, lede: str, body: str, alt: bool = False) -> str:
    cls = "stats-page alt" if alt else "stats-page"
    return (f'<section class="{cls}" aria-labelledby="{slug}">\n<div class="wrap">\n<div class="section-head">\n'
            f'<h2 id="{slug}">{title}</h2>\n<p>{lede}</p>\n</div>\n{body}\n</div>\n</section>\n')


# The figures of a group (RSP-B3 to RSP-B8) -------------------------------------------------------------------------------
# Each takes a group and whether it holds 10 runs or more, and gives its numbers as text; the markup follows the
# group's runs and nothing else (RSP-B9).


def _share_text(part: dict[str, Any], big: bool) -> tuple[str, str]:
    """(the headline, the line under it) of a share."""
    count, den = part["count"], part["denominator"]
    if big and den > 0:
        low, high = wilson(count, den)
        return f"{_percent(count, den)}%", f"{count} of {den} runs, 90% interval {low}% to {high}%"
    return f"{count} of {den}", f"{count} of {den} runs"


def _per_run_text(value: float | None) -> str:
    return "not measured" if value is None else f"{value:.2f}"


def _measure_text(part: dict[str, Any], show: Any, big: bool) -> tuple[str, str]:
    measured, den = part["measured"], part["denominator"]
    if not big:
        return f"{measured} of {den}", f"{measured} of {den} runs measured"
    if part["median"] is None or part["mean"] is None:
        return "not measured", f"{measured} of {den} runs measured"
    covered = f"all {den} runs measured" if measured == den else f"{measured} of {den} runs measured"
    return show(part["median"]), f"{covered}; mean {show(part['mean'])}"


def figures(group: dict[str, Any]) -> list[tuple[str, str, str, str]]:
    """The five figures of a group as (slug, name, headline, line under it), counts only below 10 runs (RSP-B4)."""
    big = group["runs"] >= THRESHOLD
    answers = group["answers"]
    friction = group["friction_events_per_run"]
    finished = _share_text(group["finished_without_operator_stop"], big)
    alone = _share_text(group["no_operator_answer"], big)
    if big:
        answer = (_per_run_text(answers["answers_per_run"]), f"{answers['answers_total']} answers in {group['runs']} runs")
        rub = (_per_run_text(friction["per_run"]), f"{friction['events']} events in {group['runs']} runs")
    else:
        answer = (f"{answers['answers_total']} in {group['runs']}", f"{answers['answers_total']} answers in {group['runs']} runs")
        rub = (f"{friction['events']} in {group['runs']}", f"{friction['events']} events in {group['runs']} runs")
    cost = _measure_text(group["cost_usd"], _money, big)
    time = _measure_text(group["running_time_s"], _duration, big)
    return [
        ("finished", "Finished with no operator stop", *finished),
        ("alone", "Needed no operator answer", *alone),
        ("answers", "Operator answers per run" if big else "Operator answers", *answer),
        ("friction", "Friction events per run" if big else "Friction events", *rub),
        ("cost", "Cost of a run (median)" if big else "Runs with a measured cost", *cost),
        ("time", "Running time of a run (median)" if big else "Runs with a measured running time", *time),
    ]


# The opening: what the page is and the headline figures (RSP-B1, RSP-B2, RSP-B35) ------------------------------------------


def _kpi(name: str, head: str, under: str, other: str) -> str:
    size = " long" if len(head) > 7 else ""
    return (f'<div class="kpi">\n<p class="kpi-num{size}">{_e(head)}</p>\n<p class="kpi-name">{_e(name)}</p>\n'
            f'<p class="kpi-sub">{_e(under)}</p>\n<p class="kpi-sub kpi-other">{other}</p>\n</div>')


def _opening(data: dict[str, Any]) -> str:
    groups = data["groups"]
    everything, recent = groups["all_runs"], groups["last_20_runs"]
    period = everything["period"]
    releases = len(data["version_order"]["engine_versions"])
    mine, last = figures(everything), figures(recent)
    tiles = []
    for (slug, name, head, under), (_, _, rhead, runder) in zip(mine, last):
        if slug == "friction":
            continue
        other = f"{_e(recent_label(recent))}: <strong>{_e(rhead)}</strong>"
        if slug in ("finished", "alone") and rhead.endswith("%"):
            other += f" ({_e(runder.split(',')[0])})"
        tiles.append(_kpi(name, head, under, other))
    return (
        '<div class="hero stats-hero">\n<div class="wrap">\n'
        f'<h1 id="stats-title">{everything["runs"]} real runs of one workflow, counted</h1>\n'
        '<p class="lede">tempergraph writes down every pause, retry, trip back and dollar. These are the records of '
        '<a href="../temperspec/index.html">temperspec</a>, the coding workflow I build tempergraph with: '
        f"{_plural(everything['runs'], 'run', 'runs')} on {_plural(everything['machines'], 'machine', 'machines')} "
        f"from {_date(period['start'])} to {_date(period['end'])}, across "
        f"{_plural(releases, 'engine release', 'engine releases')}. They come from one project, so they show how this "
        "workflow behaves and not how yours would.</p>\n"
        f'<div class="kpis">\n' + "\n".join(tiles) + "\n</div>\n"
        '<p class="hero-note">These figures are real and demonstrative: computed from the published run rows of this '
        "project's own development runs, a small sample from one project and not a benchmark. An orchestrating agent, "
        "not a person, answered the pauses of these runs, so human in the loop is measured as operator answers. "
        'See <a href="#stats-method">how this is counted</a>, <a href="#stats-friction">which steps were repeated</a>, '
        '<a href="#stats-versions">release over release</a> and <a href="#stats-tables">every number in tables</a>.</p>\n'
        "</div>\n</div>\n"
    )


def recent_label(group: dict[str, Any]) -> str:
    return f"Last {group['runs']} runs" if group["runs"] < 20 else "Last 20 runs"


# Where to focus: what the numbers point at (RSP-B38) ------------------------------------------------------------------------


def _insight(kicker: str, head: str, title: str, text: str, link: str) -> str:
    return (f'<article class="card insight">\n<p class="insight-kicker">{kicker}</p>\n'
            f'<p class="insight-num">{head}</p>\n<h3>{title}</h3>\n<p>{text}</p>\n'
            f'<p class="insight-link"><a href="#{link}">See the chart</a></p>\n</article>')


def _hot_cell(group: dict[str, Any]) -> tuple[str, str, dict[str, Any]] | None:
    """The friction cell with the largest share among the steps that 10 runs or more reached, ties to more events."""
    best: tuple[tuple[int, int, int], str, str, dict[str, Any]] | None = None
    for step, kinds in group["friction"].items():
        for kind, cell in kinds.items():
            den = cell["denominator"]
            if den < THRESHOLD or cell["runs"] == 0:
                continue
            key = (_percent(cell["runs"], den), cell["events"], -step_rank(step)[0])
            if best is None or key > best[0]:
                best = (key, step, kind, cell)
    return None if best is None else (best[1], best[2], best[3])


def _kind_noun(kind: str) -> str:
    if kind == "retries":
        return "Retries"
    if kind == "command_killed":
        return "Killed commands"
    if kind.startswith("loops:"):
        return f"Loops back to {step_word(kind[6:]).lower()}"
    return kind


def _kind_phrase(kind: str, step: str) -> str:
    if kind == "retries":
        return "retried it at least once"
    if kind == "command_killed":
        return "had a command killed there"
    if kind.startswith("loops:"):
        return f"were sent back from {_e(step_word(step).lower())} to {_e(step_word(kind[6:]).lower())}"
    return f"had {_e(kind)} at {_e(step_word(step).lower())}"


def _top(entries: dict[str, Any]) -> tuple[str, dict[str, Any]] | None:
    ranked = sorted(entries.items(), key=lambda item: (-item[1]["answers"], item[0]))
    return ranked[0] if ranked and ranked[0][1]["answers"] > 0 else None


def _focus(data: dict[str, Any]) -> str:
    group = data["groups"]["all_runs"]
    if group["runs"] < THRESHOLD:
        return ""
    cards = []
    hot = _hot_cell(group)
    if hot:
        step, kind, cell = hot
        share = _percent(cell["runs"], cell["denominator"])
        cards.append(_insight(
            "Biggest friction", f"{share}%", f"{_e(_kind_noun(kind))} in {_e(step_word(step).lower())}",
            f"{cell['runs']} of the {cell['denominator']} runs that reached {_e(step_word(step).lower())} "
            f"{_kind_phrase(kind, step)}, {_plural(cell['events'], 'time', 'times')} in all. "
            "The step where a fix pays back most often.", "stats-friction"))
    answers = group["answers"]
    total = answers["answers_total"]
    top_step = _top(answers["by_step"])
    if top_step and total:
        step, entry = top_step
        cards.append(_insight(
            "Where operators step in", f"{_percent(entry['answers'], total)}%",
            f"of operator answers came during {_e(step_word(step).lower())}",
            f"{entry['answers']} of {total} answers were given during {_e(step_word(step).lower())}, in "
            f"{entry['count']} of {entry['denominator']} runs. Make this step more self-sufficient and the "
            "operator has less to do.", "stats-answers"))
    top_cause = _top(answers["by_cause"])
    if top_cause:
        cause, entry = top_cause
        cards.append(_insight(
            "Most common reason to pause", str(entry["answers"]), f"pauses: {_e(cause_word(cause).lower())}",
            f"\"{_e(cause_word(cause))}\" stopped {entry['count']} of {entry['denominator']} runs to ask an "
            f"operator, {_plural(entry['answers'], 'time', 'times')} in all: the first reason to look at.", "stats-answers"))
    proceed = answers["by_decision"].get("proceed")
    if proceed and total:
        cards.append(_insight(
            "Pauses a rule could answer", f"{_percent(proceed['answers'], total)}%",
            "of operator answers were a plain proceed",
            f"{proceed['answers']} of {total} answers only said go on. A pause that nearly always ends this way is "
            "a candidate for a rule that answers it, so the run does not stop at all.", "stats-decisions"))
    if not cards:
        return ""
    return _section("stats-focus", "What these runs point at",
                    "Each card is read from the numbers further down, for all runs. The figures say where runs "
                    "needed help; they do not say why. That is what the run logs are for.",
                    '<div class="grid g2 insights">\n' + "\n".join(cards) + "\n</div>")


# Stacked bars (RSP-B16, RSP-B17) ---------------------------------------------------------------------------------------------


def _stack(label: str, parts: list[tuple[str, str, int]], total: int) -> str:
    """One bar cut into segments with a legend that names each segment and gives its number and share."""
    segs = "".join(
        f'<span class="seg {cls}" {_w(n, total)} title="{_e(name)}: {n} of {total}"></span>'
        for name, cls, n in parts if n > 0)
    keys = "".join(
        f'<li><span class="sw {cls}"></span>{_e(name)} <strong>{n}</strong>'
        + (f' <span class="pct">{_percent(n, total)}%</span>' if total >= THRESHOLD else "") + "</li>"
        for name, cls, n in parts if n > 0)
    return (f'<div class="stack">\n<p class="stack-label">{label}</p>\n<div class="stack-bar" role="img" '
            f'aria-label="{_e(label)}: ' + _e(", ".join(f"{name} {n}" for name, _, n in parts if n > 0))
            + f'">{segs}</div>\n<ul class="stack-keys">{keys}</ul>\n</div>')


def _ended(data: dict[str, Any]) -> str:
    rows: list[tuple[str, list[str]]] = [(name, []) for _, name, _ in EXIT_KEYS]
    bars = []
    for key, name in GROUPS:
        group = data["groups"][key]
        parts = [(word, cls, group["by_last_exit"][field]) for field, word, cls in EXIT_KEYS]
        bars.append(_stack(f"{name} <small>{_plural(group['runs'], 'run', 'runs')}</small>", parts, group["runs"]))
        for i, (_, _, n) in enumerate(parts):
            rows[i][1].append(f"{n} of {group['runs']}")
    everything = data["groups"]["all_runs"]
    last = everything["by_last_exit"]
    said = (f"{last['finished']} of {everything['runs']} runs ran to the end. {last['stopped']} were stopped by an "
            f"operator and {last['paused']} are paused, waiting for an answer.")
    table = _table("Runs by how their last segment ended", ["Last segment ended"] + [n for _, n in GROUPS], rows)
    note = ("<p class=\"note\">\"Finished\" counts every run whose last segment ended with the work done, also one an "
            "operator had stopped and restarted earlier; the headline \"Finished with no operator stop\" leaves those "
            "out, so it can be lower.</p>")
    body = (f'<figure class="chart" aria-labelledby="chart-exit">\n<figcaption id="chart-exit">{said}</figcaption>\n'
            + "\n".join(bars) + f"\n{note}\n</figure>\n" + _details("Show the numbers", table, "table-exit"))
    return _section("stats-ended", "How runs end",
                    "Every run ends one of a few ways: it finishes, it waits for an answer, an operator stops it, or it "
                    "runs out of budget. Each bar is the runs of a group by how their last segment ended.", body)


# Friction: the heat map (RSP-B24 to RSP-B27, RSP-B30, RSP-B31) -------------------------------------------------------------


def _heat(share: int) -> int:
    """The step of the tint of a whole percent: under 10, 10 to 24, 25 to 49, 50 to 100."""
    return 1 if share < 10 else 2 if share < 25 else 3 if share < 50 else 4


def _reached(kinds: dict[str, Any]) -> int:
    return max((cell["denominator"] for cell in kinds.values()), default=0)


def heat_map(label: str, group: dict[str, Any], slug: str) -> str:
    """Steps (rows, in workflow order) by kinds (columns); a cell is its share of the runs that reached the step, tinted
    in four steps from 10 runs at the step, counts only and hatched below."""
    friction = group["friction"]
    steps = sorted(friction, key=step_rank)
    kinds = sorted({k for s in steps for k in friction[s]}, key=kind_rank)
    if not steps:
        return f'<p class="note">{label}: no friction counters.</p>'
    heads = "".join(f'<th scope="col"><span>{_e(_kind(k))}</span></th>' for k in kinds)
    rows = []
    for step in steps:
        reached = _reached(friction[step])
        cells = []
        for kind in kinds:
            cell = friction[step].get(kind)
            if cell is None:
                cells.append('<td class="hm-none"><span class="sr">no counter</span></td>')
                continue
            runs, den, events = cell["runs"], cell["denominator"], cell["events"]
            tip = (f"{step_word(step)}, {_kind(kind).lower()}: {runs} of {den} runs, "
                   f"{_plural(events, 'event', 'events')}")
            if den < THRESHOLD:
                cells.append(f'<td class="hm-low" title="{_e(tip)}">{runs}/{den}</td>')
            else:
                share = _percent(runs, den)
                cells.append(f'<td class="hm-{_heat(share)}" title="{_e(tip)}">{share}%</td>')
        rows.append(f'<tr><th scope="row">{_e(step_word(step))}<small>{_plural(reached, "run", "runs")}</small></th>'
                    + "".join(cells) + "</tr>")
    return (f'<div class="heat"><table class="heatmap" aria-labelledby="{slug}-cap">\n'
            f'<caption id="{slug}-cap">{label} <small>{_plural(group["runs"], "run", "runs")}</small></caption>\n'
            f'<thead><tr><th scope="col"><span>Step</span></th>{heads}</tr></thead>\n<tbody>\n' + "\n".join(rows)
            + "\n</tbody>\n</table></div>")


def heat_legend() -> str:
    items = "".join(f'<li><span class="sw hm-{i + 1}"></span>{word}</li>' for i, word in enumerate(HEAT_WORDS))
    items += '<li><span class="sw hm-low"></span>fewer than 10 runs reached the step: runs with an event / runs</li>'
    items += '<li><span class="sw hm-none"></span>no counter</li>'
    return f'<ul class="hm-legend">{items}</ul>'


def _kind_legend(kinds: list[str]) -> str:
    """What each kind counts, and that a run with events of several kinds counts in the cell of each (RSP-B31)."""
    items = []
    loops = [k for k in kinds if k.startswith("loops:")]
    if "retries" in kinds:
        items.append('<li><strong>Retried</strong> <code class="raw">retries</code>: the step ran again after a failed '
                     "check, a failed step, an engine timeout or a stall.</li>")
    if "command_killed" in kinds:
        items.append('<li><strong>Command killed</strong> <code class="raw">command_killed</code>: a command was '
                     "killed at its time limit and run again on its own.</li>")
    if loops:
        raw = ", ".join(f'<code class="raw">{_e(k)}</code>' for k in loops)
        items.append(f"<li><strong>Sent back to a step</strong> {raw}: the run went back from this step to that "
                     "earlier step, by a route, an upstream claim or an attribution.</li>")
    return ('<ul class="legend">\n' + "\n".join(items) + "\n<li>A run with events of several kinds counts in the cell "
            "of each, so the cells of a row do not add up.</li>\n</ul>")


def _friction(data: dict[str, Any]) -> str:
    groups = data["groups"]
    everything = groups["all_runs"]
    kinds = sorted({k for s in everything["friction"].values() for k in s}, key=kind_rank)
    headline = everything["friction_events_per_run"]
    big = everything["runs"] >= THRESHOLD
    per = (f"{headline['per_run']:.1f} friction events per run" if big and headline["per_run"] is not None
           else f"{headline['events']} friction events in {everything['runs']} runs")
    more = [heat_map("Last 20 runs", groups["last_20_runs"], "heat-last-20")]
    for version in _engine_versions(data):
        group = groups["engine_versions"][version]
        if group["runs"] >= THRESHOLD:
            more.append(heat_map(f"Engine {_e(version)}", group, f"heat-engine-{_e(version)}"))
    body = (
        f"{heat_legend()}\n{heat_map('All runs', everything, 'heat-all')}\n"
        + _details("The same map for the last 20 runs and for each engine version of 10 runs or more",
                   '<div class="heat-more">\n' + "\n".join(more) + "\n</div>")
        + f'\n<h3>What each column counts</h3>\n{_kind_legend(kinds)}\n'
        + '<p class="note">Every count of every cell, and the maps of the smaller versions, are in '
          '<a href="#tables-friction">the friction tables</a>.</p>'
    )
    lede = (f"A run's friction is every time it had to redo work: a retried step, a killed command, a loop back to an "
            f"earlier step. These runs had {per}, summed over {_plural(len(headline['kinds_summed']), 'kind', 'kinds')}. "
            "Each cell is the share of the runs that reached a step and had that kind of event there; the stronger "
            "the colour, the more often. Steps stand in the order the workflow runs them.")
    return _section("stats-friction", "Which steps had to be repeated", lede, body, alt=True)


# Where an operator steps in (RSP-B36) -------------------------------------------------------------------------------------


def _bars(title: str, items: list[tuple[str, str, int, int, int]], total: int, slug: str) -> str:
    """Horizontal bars of answers, the largest first: (word, file word, answers, runs, runs of the group)."""
    top = max((a for _, _, a, _, _ in items), default=1)
    rows = "".join(
        f'<li><span class="label">{_named(word, raw)}</span>'
        f'<span class="track"><span class="fill" {_w(a, top)}></span></span>'
        f'<span class="value"><strong>{a}</strong> <small>in {runs} of {den} runs</small></span></li>'
        for word, raw, a, runs, den in items)
    return (f'<div class="card bars-card" id="{slug}">\n<h3>{title} <small>{total} answers</small></h3>\n'
            f'<ul class="hbars">{rows}</ul>\n</div>')


def _answer_items(group: dict[str, Any], field: str, word_of: Any) -> list[tuple[str, str, int, int, int]]:
    held = group["answers"][field]
    ranked = sorted(held.items(), key=lambda item: (-item[1]["answers"], item[0]))
    return [(word_of(n), n, e["answers"], e["count"], e["denominator"]) for n, e in ranked if e["answers"] > 0]


def _mix_parts(group: dict[str, Any]) -> list[tuple[str, str, int]]:
    held = {key: 0 for key, _, _ in MIX}
    for name, entry in group["answers"]["by_decision"].items():
        key = "back" if name.startswith("back:") else name if name in held else "other"
        held[key] += entry["answers"]
    return [(word, cls, held[key]) for key, word, cls in MIX]


def _answers(data: dict[str, Any]) -> str:
    group = data["groups"]["all_runs"]
    total = group["answers"]["answers_total"]
    cards = (_bars("At which step", _answer_items(group, "by_step", step_word), total, "bars-step")
             + _bars("For which reason", _answer_items(group, "by_cause", cause_word), total, "bars-cause"))
    recent = data["groups"]["last_20_runs"]
    rtotal = recent["answers"]["answers_total"]
    more = ('<div class="grid g2">\n'
            + _bars("At which step, last 20 runs", _answer_items(recent, "by_step", step_word), rtotal, "bars-step-20")
            + _bars("For which reason, last 20 runs", _answer_items(recent, "by_cause", cause_word), rtotal, "bars-cause-20")
            + "\n</div>")
    backs = sorted(((n, e) for n, e in group["answers"]["by_decision"].items() if n.startswith("back:")),
                   key=lambda item: (-item[1]["answers"], item[0]))
    sent = ", ".join(f"{e['answers']} to {_e(step_word(n[5:]).lower())}" for n, e in backs)
    mix = [_stack(f"{name} <small>{g['answers']['answers_total']} answers</small>", _mix_parts(g),
                  g["answers"]["answers_total"]) for key, name in GROUPS for g in [data["groups"][key]]]
    decisions = ('<h3 id="stats-decisions">What the operator decided</h3>\n'
                 '<p class="note">At each pause the operator chose to go on, retry the step, send the run back to an '
                 "earlier step, or stop it. The bars show what the operator chose, not whether the choice was right."
                 + (f" Sent back: {sent}." if sent else "") + "</p>\n"
                 '<figure class="chart" aria-labelledby="stats-decisions">\n' + "\n".join(mix) + "\n</figure>")
    per = group["answers"]["answers_per_run"]
    lede = (f"A run pauses when it cannot go on by itself, and an operator answers. These runs needed {total} answers"
            + (f", {per:.1f} per run" if group["runs"] >= THRESHOLD and per is not None else "")
            + ". The bars show where the answers were given and why the run asked, the largest first.")
    body = (f'<div class="grid g2">\n{cards}\n</div>\n'
            + _details("The same bars for the last 20 runs", more)
            + f"\n{decisions}\n<p class=\"note\">Every count is in <a href=\"#tables-answers\">the answer tables</a>.</p>")
    return _section("stats-answers", "Where a run stopped to ask", lede, body)


# Release over release (RSP-B37) -------------------------------------------------------------------------------------------


def _version_key(version: str) -> tuple[tuple[int, int, str], ...]:
    """Oldest first: the numeric parts of a version compare as numbers, any other part as text."""
    return tuple((0, int(part), "") if part.isdigit() else (1, 0, part) for part in version.split("."))


def _engine_versions(data: dict[str, Any]) -> list[str]:
    return sorted(data["groups"]["engine_versions"], key=_version_key)


def _columns(data: dict[str, Any]) -> str:
    """Runs of each engine version, oldest first, one column each with its count above and its version under."""
    versions = _engine_versions(data)
    groups = data["groups"]["engine_versions"]
    top = max((groups[v]["runs"] for v in versions), default=1)
    cols = "".join(
        f'<li><span class="col-n">{groups[v]["runs"]}</span><span class="col" {_w(groups[v]["runs"], top)}></span>'
        f'<span class="col-v">{_e(v)}</span></li>' for v in versions)
    return (f'<figure class="chart" aria-labelledby="chart-releases">\n<figcaption id="chart-releases">Runs counted '
            f"under each engine version, oldest first: {_plural(len(versions), 'release', 'releases')} over the "
            "period.</figcaption>\n"
            f'<ol class="columns" role="img" aria-label="Runs of each engine version">{cols}</ol>\n</figure>')


METRICS = (
    ("finished", "Finished with no operator stop"),
    ("alone", "Needed no operator answer"),
    ("answers", "Operator answers per run"),
    ("friction", "Friction events per run"),
    ("cost", "Median cost of a run"),
    ("time", "Median running time of a run"),
)


def _metric_value(group: dict[str, Any], slug: str) -> float | None:
    if slug == "finished":
        part = group["finished_without_operator_stop"]
        return part["count"] / part["denominator"] if part["denominator"] else None
    if slug == "alone":
        part = group["no_operator_answer"]
        return part["count"] / part["denominator"] if part["denominator"] else None
    if slug == "answers":
        return group["answers"]["answers_per_run"]
    if slug == "friction":
        return group["friction_events_per_run"]["per_run"]
    if slug == "cost":
        return group["cost_usd"]["median"]
    return group["running_time_s"]["median"]


def _compare(data: dict[str, Any]) -> str:
    """The first and the latest engine version of 10 runs or more, figure by figure, each on a scale from zero."""
    groups = data["groups"]["engine_versions"]
    big = [v for v in _engine_versions(data) if groups[v]["runs"] >= THRESHOLD]
    if len(big) < 2:
        return ('<p class="note">Fewer than two engine versions hold 10 runs or more, so no two versions are set side '
                "by side here; every version's counts are in the tables.</p>")
    old, new = big[0], big[-1]
    first = {slug: (head, under) for slug, _, head, under in figures(groups[old])}
    last = {slug: (head, under) for slug, _, head, under in figures(groups[new])}
    rows = []
    for slug, name in METRICS:
        a, b = _metric_value(groups[old], slug), _metric_value(groups[new], slug)
        if a is None or b is None:
            rows.append(f'<li><span class="dl-name">{_e(name)}</span><span class="dl-none">not measured</span></li>')
            continue
        top = max(a, b) * 1.15 or 1
        pa, pb = round(a / top * 1000), round(b / top * 1000)  # per mille of the row's scale, which starts at zero
        rows.append(
            f'<li><span class="dl-name">{_e(name)}</span>'
            f'<span class="dl-track" style="--a:{pa};--b:{pb};--d:1000">'
            f'<span class="dl-dot old" {_w(pa, 1000)} title="{_e(old)}: {_e(first[slug][1])}"></span>'
            f'<span class="dl-dot new" {_w(pb, 1000)} title="{_e(new)}: {_e(last[slug][1])}"></span></span>'
            f'<span class="dl-vals"><span class="old-v">{_e(first[slug][0])}</span> '
            f'<span class="arrow">to</span> <strong>{_e(last[slug][0])}</strong></span></li>')
    key = (f'<ul class="dl-key"><li><span class="dl-dot old"></span>Engine {_e(old)} '
           f'<small>{_plural(groups[old]["runs"], "run", "runs")}</small></li>'
           f'<li><span class="dl-dot new"></span>Engine {_e(new)} <small>{_plural(groups[new]["runs"], "run", "runs")}'
           "</small></li></ul>")
    return (f'<h3>The first and the latest version of 10 runs or more</h3>\n{key}\n<ul class="dumbbells">'
            + "".join(rows) + "</ul>\n"
            '<p class="note">Each row has its own scale from zero. Engine and workflow versions changed together and '
            "the tasks of the runs differ, so this shows what the runs of each version needed, not what a version "
            "caused. From 23 December 2026 some runs used Claude Sonnet 5.6 instead of 5.5 and cost more, so a rise in cost "
            "after that date is not the engine's alone. Versions of fewer than 10 runs show counts only, in the tables.</p>")


def _versions(data: dict[str, Any]) -> str:
    body = (f"{_columns(data)}\n{_compare(data)}\n"
            '<p class="note">Every figure of every engine and workflow version is in '
            '<a href="#tables-versions">the version tables</a>.</p>')
    lede = ("Every run is counted under the engine and workflow versions it started on, so each release gets its own "
            "figures. The engine shipped often in this period; most releases ran only a couple of runs, too few for a "
            "rate.")
    return _section("stats-versions", "The figures, release by release", lede, body, alt=True)


# How we count (RSP-B11 to RSP-B15) -------------------------------------------------------------------------------------------


def _method(data: dict[str, Any]) -> str:
    groups = data["groups"]
    everything = groups["all_runs"]
    period = everything["period"]
    lists = []
    for kind, name in (("engine_versions", "Engine"), ("workflow_versions", "Workflow")):
        items = "".join(f"<li>{name} {_e(v)}: {_plural(groups[kind][v]['runs'], 'run', 'runs')}</li>"
                        for v in sorted(groups[kind], key=_version_key))
        lists.append(f'<ul class="versions">{items}</ul>')
    terms = (
        ("Run", ("one task from start to end, however many times it paused and resumed. A part between two pauses is "
                "a segment.")),
        ("Operator answer", ("a decision given at a pause: proceed, retry, send back or stop. Here an orchestrating "
                            "agent gave them; the engine re-opening a run on its own is not one.")),
        ("Finished with no operator stop", ("the run's last segment ended with the work done and no operator stopped "
                                           "it on the way.")),
        ("Friction event", ("a retry, a killed command or a loop back to an earlier step. Kinds overlap, so this is a "
                           "measure of friction, not a count of separate incidents.")),
        ("Cost", ("estimated from the tokens of every model session at API list prices. A segment that called no model "
                 "costs nothing.")),
        ("Running time", ("the wall-clock time of the run's segments, checks and test runs included; time spent "
                         "waiting for an answer between segments is not counted.")),
        ("90% interval", ("the range the share would likely fall in with more runs like these (Wilson score). A wide "
                         "range means few runs.")),
        ("Counts only", "a group of fewer than 10 runs shows its counts, never a rate, a per-run value or a median."),
    )
    dl = "".join(f"<dt>{t}</dt><dd>{d}</dd>" for t, d in terms)
    body = (
        '<div class="grid g2 method">\n<div>\n<h3>What the figures are</h3>\n<div class="disclaimer">\n'
        "<p><strong>These figures are real and demonstrative.</strong> They are computed from the published run rows "
        "of this project's own development runs: a small sample from one project, shown to make visible how much "
        "supervision the runs needed, not a benchmark.</p>\n"
        f"<p>All runs: {_plural(everything['runs'], 'run', 'runs')} on "
        f"{_plural(everything['machines'], 'machine', 'machines')}. Runs of each version:</p>\n"
        + "\n".join(lists) +
        "\n<p>An orchestrating agent, not a person, answered the pauses of these runs, so human in the loop is "
        "measured as operator answers.</p>\n</div>\n"
        '<h3>Not measured yet</h3>\n<ul class="not-measured">\n'
        "<li><strong>Hand fixes at landing</strong>: changes a person makes by hand when a run's work is merged "
        "are not recorded in any run row, so nothing counts them.</li>\n"
        "<li><strong>A person's share of answers</strong>: an orchestrating agent answered the pauses, so no run row "
        "holds an answer that a person gave.</li>\n"
        "<li><strong>Lines changed</strong>: no run row records how many lines of the repository a run changed.</li>\n"
        "</ul>\n"
        f'<p class="source">Built by <code>tempergraph aggregate</code> from the run rows at commit '
        f'<code>{_e(data["source"]["commit"])}</code> of the statistics branch. All runs span {_date(period["start"])} '
        f'to {_date(period["end"])}. The counting rules are in '
        '<a href="https://github.com/dbr0vskyi/tempergraph/blob/main/site/tools/run-stats-counting-rules.md">'
        "run-stats-counting-rules.md</a>.</p>\n</div>\n"
        f'<div>\n<h3>The words on this page</h3>\n<dl class="terms">{dl}</dl>\n</div>\n</div>'
    )
    return _section("stats-method", "How this is counted",
                    "Every number on this page comes from one data file that the engine writes from the published run "
                    "rows, and from nothing else. Here is what the numbers are, and what they leave out.", body)


# Every number in tables (RSP-B16, RSP-B24, RSP-B28, RSP-B32) ---------------------------------------------------------------


def _five_table(data: dict[str, Any]) -> str:
    cols = [(name, figures(data["groups"][key])) for key, name in GROUPS]
    rows = []
    for i, (_, name, _, _) in enumerate(cols[0][1]):
        rows.append((_e(name), [f"<strong>{_e(f[i][2])}</strong><br><small>{_e(f[i][3])}</small>" for _, f in cols]))
    return _table("The figures of all runs and of the last 20 runs", ["Figure"] + [n for n, _ in cols], rows)


def _versions_table(data: dict[str, Any], kind: str, name: str) -> str:
    groups = data["groups"][kind]
    heads = [f"{name} version"] + [n for _, n, _, _ in figures(next(iter(groups.values())))] if groups else [f"{name} version"]
    rows = []
    for version in sorted(groups, key=_version_key):
        group = groups[version]
        tag = "" if group["runs"] >= THRESHOLD else ", counts only"
        cells = [f"<strong>{_e(h)}</strong><br><small>{_e(u)}</small>" for _, _, h, u in figures(group)]
        rows.append((f'{_e(version)} <small>{_plural(group["runs"], "run", "runs")}{tag}</small>', cells))
    return _table(f"The figures of each {name.lower()} version, oldest first", heads, rows)


def _answers_table(data: dict[str, Any], field: str, head: str, word_of: Any) -> str:
    names = sorted({n for key, _ in GROUPS for n in data["groups"][key]["answers"][field]})
    heads = [head]
    for _, gname in GROUPS:
        heads += [f"{gname}: runs", f"{gname}: answers"]
    rows = []
    for n in names:
        cells = []
        for key, _ in GROUPS:
            group = data["groups"][key]
            entry = group["answers"][field].get(n, {"count": 0, "denominator": group["runs"], "answers": 0})
            cells += [f"{entry['count']} of {entry['denominator']}", str(entry["answers"])]
        rows.append((_named(word_of(n), n), cells))
    return _table(f"Runs and operator answers by {head.lower()}", heads, rows)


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
    steps = sorted(friction, key=step_rank)
    caption = f"{label}: {_plural(group['runs'], 'run', 'runs')}"
    if not steps:
        return (f'<div class="table-scroll"><table>\n<caption>{caption}</caption>\n<tbody>\n'
                "<tr><td>No friction counters in this group</td></tr>\n</tbody>\n</table></div>")
    kinds = sorted({kind for step in steps for kind in friction[step]}, key=kind_rank)
    heads = '<th scope="col">Step</th>' + "".join(f'<th scope="col">{_e(_kind(k))}</th>' for k in kinds)
    body = "\n".join(
        f'<tr><th scope="row">{_named(step_word(step), step)}</th>'
        + "".join(_friction_cell(friction[step].get(k)) for k in kinds) + "</tr>"
        for step in steps
    )
    return (f'<div class="table-scroll"><table>\n<caption>{caption}</caption>\n<thead><tr>{heads}</tr></thead>\n'
            f"<tbody>\n{body}\n</tbody>\n</table></div>")


def _tables(data: dict[str, Any]) -> str:
    groups = [("all-runs", "All runs", data["groups"]["all_runs"]),
              ("last-20-runs", "Last 20 runs", data["groups"]["last_20_runs"])]
    for version in _engine_versions(data):
        groups.append((f"engine-{_e(version)}", f"Engine {_e(version)}", data["groups"]["engine_versions"][version]))
    links = "".join(f'<li><a href="#friction-{slug}">{label}</a></li>' for slug, label, _ in groups)
    friction = "\n".join(f'<h4 id="friction-{slug}">{label}: friction by step and kind</h4>\n{_friction_table(label, g)}'
                         for slug, label, g in groups)
    parts = [
        ("tables-figures", "The six figures, all runs and last 20 runs", _five_table(data)),
        ("tables-versions", "The figures of each engine version and each workflow version",
         _versions_table(data, "engine_versions", "Engine") + "\n" + _versions_table(data, "workflow_versions", "Workflow")),
        ("tables-answers", "Operator answers by step, reason and decision",
         _answers_table(data, "by_step", "Step", step_word) + "\n" + _answers_table(data, "by_cause", "Cause", cause_word)
         + "\n" + _answers_table(data, "by_decision", "Decision", _decision)),
        ("tables-friction", "Friction by step and kind, for every group",
         ('<p class="note">A cell shows the runs with an event against the runs that reached the step, and the events '
          f"themselves; from 10 runs at a step it also shows the share. Groups:</p>\n<ul class=\"friction-links\">{links}"
          f"</ul>\n{friction}")),
    ]
    body = "\n".join(f'<h3 id="{slug}">{title}</h3>\n{_details("Show the table", table)}' for slug, title, table in parts)
    return _section("stats-tables", "Every number, in tables",
                    "The charts above draw from these tables. Each figure has its count and its denominator.", body,
                    alt=True)


def render(data: dict[str, Any]) -> str:
    """The content of `<main>` for the statistics page."""
    return (_opening(data) + _focus(data) + _ended(data) + _friction(data) + _answers(data) + _versions(data)
            + _yours() + _method(data) + _tables(data))


def _yours() -> str:
    """What a visitor gets from the engine for a workflow of their own."""
    return (
        '<section class="stats-page stats-cta" aria-labelledby="stats-yours">\n<div class="wrap">\n<div class="cta-card">\n'
        '<div>\n<h2 id="stats-yours">You get the same numbers for your own workflow</h2>\n'
        "<p>Nothing on this page is special to temperspec. Every workflow that runs on tempergraph records the same "
        "pauses, answers, retries, loops, cost and time, per step and per release. <code>tempergraph report</code> "
        "reads them on your machine, and <code>tempergraph aggregate</code> turns published run rows into the data "
        "file behind this page.</p>\n"
        "<p>Why record it at all: in METR's randomised trial of early 2025, experienced developers took 19% longer "
        "with AI tools and afterwards still believed they had been 20% faster "
        '(<a href="https://metr.org/blog/2025-07-10-early-2025-ai-experienced-os-dev-study/">METR, 10 July 2025</a>; '
        "METR has since marked the slowdown figure out of date). How a run felt is not a measure of it.</p>\n</div>\n"
        '<div class="ctas">\n<a class="btn btn-primary" href="../docs/getting-started/index.html">Get started</a>\n'
        '<a class="btn btn-line" href="../build-a-workflow/index.html">Build a workflow</a>\n</div>\n'
        "</div>\n</div>\n</section>\n"
    )
