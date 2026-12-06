"""The charts of the run statistics page: inline SVG and a heat map, all drawn from the loaded data file.

Every mark is placed by arithmetic (a length or a height is its value times the chart's scale), every colour is a CSS
class that the stylesheet maps to a colour token of the site, and no chart loads anything. Each SVG is at most 360 units
wide and its text is 13 units, so a phone shows it at 0.88 of its size or more. A group of fewer than 10 runs never gets
a rate, a median or a mark on a value axis: it gets a hollow marker on the baseline with its count of runs.

Spec: `plugins/tempergraph/docs/specs/run-statistics-charts.spec.md` (RSC).
"""

from __future__ import annotations

import html
import math
from typing import Any, Callable

THRESHOLD = 10  # RSP-B4
WIDTH = 360
FONT = 13
STEP_ORDER = (  # the order in which the workflow runs its steps (RSC-B1); a step it does not list follows, by name
    "triage", "discovery_short", "read_gap", "ask_owner", "discovery", "plan", "expand", "phase", "code",
    "regeneration", "independent_review", "outcome",
)
HEAT_WORDS = ("0%", "1 to 9%", "10 to 24%", "25 to 49%", "50 to 100%")
ENDED = (("finished", "finished"), ("paused", "paused"), ("stopped", "stopped"),
         ("ended_on_budget_or_failure", "failed"), ("other", "other"))
MIX = (("proceed", "proceed"), ("retry", "retry"), ("back", "sent back"), ("stop", "stop"), ("other", "other"))


def _e(value: Any) -> str:
    return html.escape(str(value))


def _n(value: float) -> str:
    return f"{value:.2f}".rstrip("0").rstrip(".") if value else "0"


def text_width(text: str, size: float = FONT) -> float:
    """The width that the page's tests and layout assume for a text: 0.6 of the font size for each character."""
    return 0.6 * size * len(text)


def percent(count: int, den: int) -> int:
    return (200 * count + den) // (2 * den)


def heat_step(count: int, den: int) -> int:
    """0 for no run, then 1 to 4 for 1 to 9, 10 to 24, 25 to 49 and 50 to 100 percent of the runs (RSC-B1)."""
    share = percent(count, den)
    if count == 0:
        return 0
    return 1 if share < 10 else 2 if share < 25 else 3 if share < 50 else 4


def nice(maximum: float) -> float:
    """The smallest of 1, 2, 3, 4, 5, 6, 8, 10 times a power of ten that is at least `maximum`."""
    if maximum <= 0:
        return 1.0
    magnitude = 10 ** math.floor(math.log10(maximum))
    for factor in (1, 2, 3, 4, 5, 6, 8, 10):
        if factor * magnitude >= maximum - 1e-12:
            return float(factor * magnitude)
    return 10.0 * magnitude


class Canvas:
    """One SVG: its parts and the boxes of its texts, so a label can be placed where no other text is."""

    def __init__(self, uid: str, height: float, label: str) -> None:
        self.uid, self.height, self.label = uid, height, label
        self.parts: list[str] = []
        self.defs: list[str] = []
        self.boxes: list[tuple[float, float, float, float]] = []

    @staticmethod
    def box(x: float, y: float, text: str, anchor: str) -> tuple[float, float, float, float]:
        w = text_width(text)
        left = x if anchor == "start" else x - w / 2 if anchor == "middle" else x - w
        return (left, y - FONT, left + w, y + 0.25 * FONT)

    def free(self, box: tuple[float, float, float, float]) -> bool:
        inside = box[0] >= 0 and box[2] <= WIDTH and box[1] >= 0 and box[3] <= self.height
        return inside and all(box[2] <= b[0] or b[2] <= box[0] or box[3] <= b[1] or b[3] <= box[1] for b in self.boxes)

    def text(self, x: float, y: float, text: str, anchor: str = "start", cls: str = "t") -> None:
        self.boxes.append(self.box(x, y, text, anchor))
        self.parts.append(f'<text x="{_n(x)}" y="{_n(y)}" font-size="{FONT}" text-anchor="{anchor}" class="{cls}">{_e(text)}</text>')

    def place(self, text: str, cx: float, ys: list[float], cls: str = "t") -> None:
        """Put a text centred on `cx` (moved sideways to stay inside) on the first baseline of `ys` where no text is."""
        w = text_width(text)
        x = min(max(cx - w / 2, 1), WIDTH - 1 - w)
        for y in ys:
            if self.free(self.box(x, y, text, "start")):
                self.text(x, y, text, "start", cls)
                return
        raise ValueError(f"no free place for the text {text!r}")

    def rect(self, x: float, y: float, w: float, h: float, cls: str, fill: str = "", title: str = "") -> None:
        extra = f' fill="{fill}"' if fill else ""
        inner = f"<title>{_e(title)}</title>" if title else ""
        self.parts.append(f'<rect x="{_n(x)}" y="{_n(y)}" width="{_n(w)}" height="{_n(h)}" class="{cls}"{extra}>{inner}</rect>')

    def line(self, x1: float, y1: float, x2: float, y2: float, cls: str) -> None:
        self.parts.append(f'<line x1="{_n(x1)}" y1="{_n(y1)}" x2="{_n(x2)}" y2="{_n(y2)}" class="{cls}"/>')

    def circle(self, x: float, y: float, r: float, cls: str, title: str = "") -> None:
        inner = f"<title>{_e(title)}</title>" if title else ""
        self.parts.append(f'<circle cx="{_n(x)}" cy="{_n(y)}" r="{_n(r)}" class="{cls}">{inner}</circle>')

    def pattern(self, index: int) -> str:
        """The fill of series `index` (1 to 5): solid for the first, then four patterns, so colour is never alone."""
        if index == 1:
            return ""
        pid = f"{self.uid}-p{index}"
        marks = {
            2: "M-1 7 L7 -1 M-1 13 L13 -1 M5 13 L13 5",
            3: "M3 0 L3 12 M9 0 L9 12",
            4: "M0 0 L12 12 M12 0 L0 12",
            5: "M0 3 L12 3 M0 9 L12 9",
        }[index]
        self.defs.append(
            f'<pattern id="{pid}" width="12" height="12" patternUnits="userSpaceOnUse"><rect width="12" height="12" class="f{index}"/>'
            f'<path d="{marks}" class="pt"/></pattern>')
        return f"url(#{pid})"

    def svg(self) -> str:
        defs = f"<defs>{''.join(self.defs)}</defs>" if self.defs else ""
        return (f'<svg viewBox="0 0 {WIDTH} {_n(self.height)}" role="img" aria-label="{_e(self.label)}" class="vis-svg">'
                f"{defs}{''.join(self.parts)}</svg>")


# Per-version charts (RSC-B4) -------------------------------------------------------------------------------------------

LEFT, RIGHT, TOP, PLOT_H = 50, 26, 24, 110
BASE = TOP + PLOT_H


def _money(v: float) -> str:
    return f"${v:.2f}"


def _duration(seconds: float) -> str:
    hours, minutes = divmod(round(seconds / 60), 60)
    return f"{hours} h {minutes:02d} min"


def _wilson(count: int, den: int) -> tuple[int, int]:
    from statspage import wilson
    return wilson(count, den)


def _share(part: dict[str, Any]) -> tuple[float, str, tuple[int, int]] | None:
    count, den = part["count"], part["denominator"]
    if den == 0:
        return None
    return 100 * count / den, f"{percent(count, den)}%", _wilson(count, den)


def _plain(value: float | None, show: Callable[[float], str], scale: float = 1.0) -> tuple[float, str, None] | None:
    return None if value is None else (value / scale, show(value), None)


# (key, title, what the sentence says, getter, kind of axis)
METRICS: tuple[tuple[str, str, str, Callable[[dict[str, Any]], Any], str], ...] = (
    ("no-answer", "Runs with no operator answer", "Share of runs with no operator answer",
     lambda g: _share(g["no_operator_answer"]), "pct"),
    ("answers", "Operator answers per run", "Operator answers per run",
     lambda g: _plain(g["answers"]["answers_per_run"], lambda v: f"{v:.2f}"), "count"),
    ("friction", "Friction events per run", "Friction events per run",
     lambda g: _plain(g["friction_events_per_run"]["per_run"], lambda v: f"{v:.2f}"), "count"),
    ("finished", "Runs finished without an operator's stop", "Share of runs finished without an operator's stop",
     lambda g: _share(g["finished_without_operator_stop"]), "pct"),
    ("cost", "Median cost of a run", "Median cost of a run",
     lambda g: _plain(g["cost_usd"]["median"], _money), "money"),
    ("time", "Median running time of a run", "Median running time of a run",
     lambda g: _plain(g["running_time_s"]["median"], _duration, 3600.0), "hours"),
)
TICKS = {"pct": lambda t: f"{t:g}%", "count": lambda t: f"{t:g}", "money": lambda t: f"${t:g}", "hours": lambda t: f"{t:g} h"}


def version_sentence(what: str, points: list[tuple[str, str]]) -> str:
    """What moved between the first and the last version of 10 runs or more, in one template whichever way it moved."""
    if not points:
        return f"{what}: no version has 10 runs or more, so no figure is shown."
    if len(points) == 1:
        return f"{what}: {points[0][1]} in {points[0][0]}, the only version of 10 runs or more."
    (v1, s1), (v2, s2) = points[0], points[-1]
    return f"{what}: from {s1} in {v1} to {s2} in {v2}, between the first and the last version of 10 runs or more."


def version_chart(uid: str, kind_word: str, versions: list[str], groups: dict[str, dict[str, Any]], metric: tuple[Any, ...]) -> tuple[str, str]:
    """One small chart of a metric over `versions` in the given order, and the sentence under it."""
    _, title, what, getter, axis = metric
    n = len(versions)
    band = (WIDTH - LEFT - RIGHT) / n
    cells = []  # (version, runs, shown value or None)
    for v in versions:
        g = groups[v]
        cells.append((v, g["runs"], getter(g) if g["runs"] >= THRESHOLD else None))
    values = [c[2] for c in cells if c[2] is not None]
    top = max([x[0] for x in values] + [x[2][1] for x in values if x[2]] + [0.0])
    maximum = min(nice(top), 100.0) if axis == "pct" else nice(top)
    scale = PLOT_H / maximum
    height = BASE + 52
    words = []
    for v, runs, shown in cells:
        words.append(f"{v} {shown[1]}" if shown else (f"{v} {runs} runs, no figure" if runs < THRESHOLD else f"{v} not measured"))
    c = Canvas(uid, height, f"{title} by {kind_word} version, axis from zero to {TICKS[axis](maximum)}: " + "; ".join(words))
    for t in (0, maximum / 2, maximum):
        y = BASE - t * scale
        c.line(LEFT, y, WIDTH - RIGHT, y, "axis" if t == 0 else "grid")
        c.text(LEFT - 6, y + 4, TICKS[axis](t), "end", "t2")
    xs = [LEFT + (i + 0.5) * band for i in range(n)]
    label_w = max(text_width(v) for v in versions) + 6
    stride = max(1, math.ceil(label_w / band))
    for i, v in enumerate(versions):
        if (n - 1 - i) % stride == 0:
            c.text(xs[i], BASE + 44, v, "middle", "t2")
        if cells[i][2] is None:
            c.text(xs[i], BASE + 26, f"n={cells[i][1]}", "middle", "t2")
    drawn = [(i, cells[i][2]) for i in range(n) if cells[i][2] is not None]
    for (i, a), (j, b) in zip(drawn, drawn[1:]):
        dash = "k1 dash" if j - i > 1 else "k1"
        c.line(xs[i], BASE - a[0] * scale, xs[j], BASE - b[0] * scale, dash)
    for i, (v, runs, shown) in enumerate(cells):
        if shown is None:
            if runs < THRESHOLD:
                c.circle(xs[i], BASE, 4, "hollow", f"{v}: {runs} runs, under 10, so no figure")
            continue
        value, label, interval = shown
        if interval:
            lo, hi = interval[0] * scale, interval[1] * scale
            c.line(xs[i], BASE - lo, xs[i], BASE - hi, "k1")
            c.line(xs[i] - 3, BASE - lo, xs[i] + 3, BASE - lo, "k1")
            c.line(xs[i] - 3, BASE - hi, xs[i] + 3, BASE - hi, "k1")
        c.circle(xs[i], BASE - value * scale, 3.5, "f1", f"{v}: {label}")
    for index in dict.fromkeys([drawn[0][0], drawn[-1][0]] if drawn else []):
        value, label, interval = cells[index][2]
        high = BASE - (interval[1] if interval else value) * scale if interval else BASE - value * scale
        low = BASE - (interval[0] if interval else value) * scale if interval else BASE - value * scale
        c.place(label, xs[index], [high - 6, high - 22, low + 18, low + 34])
    named = [(cells[i][0], cells[i][2][1]) for i, _ in drawn]
    return c.svg(), version_sentence(what, named)


def version_key() -> str:
    """The key of the marks that every per-version chart uses."""
    c = Canvas("vkey", 54, "Key: a filled point is a version of 10 runs or more, a whisker its 90 percent interval, a hollow "
                           "marker with n a version of fewer than 10 runs with its count of runs and no figure, a dashed line a gap")
    c.circle(8, 12, 3.5, "f1")
    c.text(20, 17, "version of 10 runs or more", "start", "t2")
    c.circle(8, 36, 4, "hollow")
    c.text(20, 41, "n=2: a version of 2 runs, no figure", "start", "t2")
    return c.svg()


# Bars (RSC-B2) ---------------------------------------------------------------------------------------------------------

BAR_ROW = 38


def bars_chart(uid: str, title: str, items: list[tuple[str, int]], total: str) -> str:
    """Horizontal bars of (name, value) sorted by value, the largest first, each with its value written on or beside it."""
    ordered = sorted(items, key=lambda it: (-it[1], it[0]))
    peak = max([v for _, v in ordered] + [1])
    scale = 296 / peak
    c = Canvas(uid, BAR_ROW * len(ordered) + 2, f"{title}: " + ", ".join(f"{k} {v}" for k, v in ordered) + f"; {total}")
    for r, (name, value) in enumerate(ordered):
        y = r * BAR_ROW
        c.text(2, y + 13, name, "start", "t")
        length = value * scale
        if length > 0:
            c.rect(2, y + 18, length, 14, "f1", title=f"{name}: {value}")
        label = str(value)
        if length > text_width(label) + 8:
            c.text(2 + length - 4, y + 30, label, "end", "tin")
        else:
            c.text(2 + length + 5, y + 30, label, "start", "t")
    return c.svg()


# Stacked bars (RSC-B3) ---------------------------------------------------------------------------------------

GAP = 2


def segments(counts: list[int]) -> list[tuple[float, float]]:
    """The (x, width) of each segment of a stacked bar of 356 units: a segment of no run has no rect, a gap of 2 units
    stands between two drawn segments, and the widths are in proportion to the counts."""
    total = sum(counts)
    drawn = sum(1 for k in counts if k)
    usable = (WIDTH - 4) - GAP * max(drawn - 1, 0)
    out, x = [], 2.0
    for k in counts:
        w = k / total * usable if total else 0.0
        out.append((x, w))
        if k:
            x += w + GAP
    return out


def stacked_chart(uid: str, title: str, rows: list[tuple[str, list[int]]], names: list[str]) -> str:
    """One bar for each row, its segments in the order of `names`, each count written under its segment, and a legend."""
    pitch = 76
    legend_rows = 1
    x = 0.0
    for name in names:
        step = 18 + text_width(name) + 14
        if x + step > WIDTH:
            legend_rows, x = legend_rows + 1, 0.0
        x += step
    height = pitch * len(rows) + 22 * legend_rows + 4
    said = "; ".join(f"{label}: " + ", ".join(f"{nm} {k}" for nm, k in zip(names, counts)) for label, counts in rows)
    c = Canvas(uid, height, f"{title}. {said}")
    fills = [c.pattern(i + 1) for i in range(len(names))]
    for r, (label, counts) in enumerate(rows):
        y = r * pitch
        c.text(2, y + 13, label, "start", "t")
        for i, ((sx, sw), k) in enumerate(zip(segments(counts), counts)):
            if not k:
                continue
            c.rect(sx, y + 20, sw, 16, f"f{i + 1}", fills[i], f"{label}, {names[i]}: {k} of {sum(counts)}")
            c.place(str(k), sx + sw / 2, [y + 52, y + 68])
    ly, x = pitch * len(rows) + 14, 0.0
    for i, name in enumerate(names):
        step = 18 + text_width(name) + 14
        if x + step > WIDTH:
            ly, x = ly + 22, 0.0
        c.rect(x + 2, ly - 11, 12, 12, f"f{i + 1}", fills[i])
        c.text(x + 18, ly, name, "start", "t2")
        x += step
    return c.svg()


def ended_rows(data: dict[str, Any]) -> list[tuple[str, list[int]]]:
    """All runs, the last 20 runs and each engine version of 10 runs or more, by how the last segment ended."""
    groups = [("All runs", data["groups"]["all_runs"]), ("Last 20 runs", data["groups"]["last_20_runs"])]
    groups += [(f"Engine {v}", data["groups"]["engine_versions"][v]) for v in data["version_order"]["engine_versions"]
               if data["groups"]["engine_versions"][v]["runs"] >= THRESHOLD]
    return [(f"{label}, {g['runs']} runs", [g["by_last_exit"][key] for key, _ in ENDED]) for label, g in groups]


def mix_counts(group: dict[str, Any]) -> list[int]:
    """The answers of a group by decision: proceed, retry, every sent-back decision together, stop, any other."""
    held = {key: 0 for key, _ in MIX}
    for name, entry in group["answers"]["by_decision"].items():
        key = "back" if name.startswith("back:") else name if name in held else "other"
        held[key] += entry["answers"]
    return [held[key] for key, _ in MIX]


def mix_rows(data: dict[str, Any]) -> list[tuple[str, list[int]]]:
    return [(f"{label}, {g['answers']['answers_total']} answers", mix_counts(g))
            for label, g in (("All runs", data["groups"]["all_runs"]), ("Last 20 runs", data["groups"]["last_20_runs"]))]


# The heat map of friction (RSC-B1) -----------------------------------------------------------------------------


def step_rank(step: str) -> tuple[int, str]:
    return (STEP_ORDER.index(step), step) if step in STEP_ORDER else (len(STEP_ORDER), step)


def kind_rank(kind: str) -> tuple[int, str]:
    return (0 if kind == "retries" else 1 if kind == "command_killed" else 2, kind)


def heat_map(label: str, group: dict[str, Any], steps: list[str], kinds: list[str], name_of: Callable[[str], str]) -> str:
    """A grid of steps (rows) by kinds (columns); a cell is tinted in one of five steps by its share of the runs that
    reached the step, or, where fewer than 10 reached it, shows its counts on a hatched cell with no tint."""
    friction = group["friction"]
    rows = []
    head = '<div class="hm-row"><span class="hm-step"></span>' + "".join(f'<span class="hm-col">{_e(name_of(k))}</span>' for k in kinds) + "</div>"
    for step in steps:
        cells = []
        for kind in kinds:
            cell = friction.get(step, {}).get(kind)
            if cell is None:
                cells.append('<span class="hm-cell hm-none" title="no counter"></span>')
                continue
            runs, den = cell["runs"], cell["denominator"]
            title = f"{step}, {name_of(kind)}: {runs} of {den} runs, {cell['events']} events"
            if den < THRESHOLD:
                cells.append(f'<span class="hm-cell hm-low" title="{_e(title)}">{runs}/{den}</span>')
            else:
                share = percent(runs, den)
                cells.append(f'<span class="hm-cell hm-{heat_step(runs, den)}" title="{_e(title + f", {share}%")}">{share}%</span>')
        rows.append(f'<div class="hm-row"><span class="hm-step">{_e(step)}</span>{"".join(cells)}</div>')
    said = f"{label}, {group['runs']} runs: share of the runs that reached each step with an event of each kind, in the table below"
    return f'<div class="hm"><h4>{_e(label)} <small>{group["runs"]} runs</small></h4><div class="heat" role="img" aria-label="{_e(said)}">{head}{"".join(rows)}</div></div>'


def heat_legend() -> str:
    swatches = "".join(f'<li><span class="hm-cell hm-{i}"></span> {w}</li>' for i, w in enumerate(HEAT_WORDS))
    return ('<ul class="hm-legend">' + swatches + '<li><span class="hm-cell hm-low"></span> fewer than 10 runs reached the step: '
            'runs with an event/runs that reached it</li><li><span class="hm-cell hm-none"></span> no counter</li></ul>')
