"""Task c622: the discovery check reports each written spec's and decision record's size against its limit, passing or
not, in one form `<figure> <unit> <within|over> <limit>` (DIS-B5). `AC <n>` are the task's."""

from __future__ import annotations

import importlib
import subprocess
import time
from pathlib import Path
from typing import Any

from tempergraph.package.loader import load_package
from tempergraph.run.checks import CheckContext, GitFacts, run_check

ROOT = Path(__file__).resolve().parents[1]
SPEC = load_package(ROOT).spec
fmt = importlib.import_module("tgwf_temperspec.specfmt")
DISCOVERY = ROOT / "evals" / "checks" / "discovery"
FIXTURE = DISCOVERY / "must-pass" / "2-new-spec"
SPEC_PATH = "docs/specs/config-file.spec.md"
RECORD = "docs/adr/config-errors-go-to-standard-error.adr.md"


def _copy(src: Path, dst: Path) -> Path:
    for f in sorted(p for p in src.rglob("*") if p.is_file()):
        target = dst / f.relative_to(src)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(f.read_bytes())
    return dst


def _discovery(work: Path) -> Any:
    ctx = CheckContext(unit="discovery", workdir=work, request={}, artifacts={"discovery": {"handoff": "handoff.md"}},
                       git=GitFacts(), allow=SPEC.allow_commands, out_dir=work.parent / f"{work.name}.out",
                       deadline_at=time.monotonic() + 60)
    return run_check(SPEC.units["discovery"].gate, ctx)[0]


def _named(res: Any, criterion: str) -> list[Any]:
    return [f for f in res.findings if f.criterion == criterion]


def _sized(base: str, lines: int, size: int) -> str:
    """The spec with filler lines in its Purpose: exactly `lines` lines and `size` bytes."""
    count = lines - len(base.splitlines())
    assert count > 0
    each = [20] * count
    extra = size - len(base.encode("utf-8")) - sum(each)
    each = [n + extra // count + (1 if i < extra % count else 0) for i, n in enumerate(each)]
    text = base.replace("\n## Behaviours", "".join("x" * (n - 1) + "\n" for n in each) + "\n## Behaviours", 1)
    assert len(text.splitlines()) == lines and len(text.encode("utf-8")) == size
    return text


def _with_spec(work: Path, lines: int, size: int) -> Any:
    _copy(FIXTURE, work)
    path = work / SPEC_PATH
    path.write_text(_sized(path.read_text(encoding="utf-8"), lines, size), encoding="utf-8")
    return _discovery(work)


def test_a_spec_at_and_one_over_its_limits_reports_both_figures(tmp_path: Path) -> None:
    # DIS-AC5, AC 1, AC 4
    res = _with_spec(tmp_path / "at", 400, 30_720)
    budget = _named(res, "ts-dis-budget")
    assert [f.status for f in budget] == ["pass"] and budget[0].place == SPEC_PATH
    assert "400 lines within 400" in budget[0].message and "30,720 bytes within 30,720" in budget[0].message
    res = _with_spec(tmp_path / "over", 401, 30_000)
    budget = _named(res, "ts-dis-budget")
    assert res.result == "FAIL" and [f.status for f in budget] == ["fail"]
    assert "401 lines over 400" in budget[0].message and "30,000 bytes within 30,720" in budget[0].message
    assert "split the spec by capability" in budget[0].fix


def test_a_failing_spec_stands_before_a_passing_one_and_each_has_one_finding(tmp_path: Path) -> None:
    # DIS-AC5, AC 1
    _copy(FIXTURE, tmp_path)
    small = "docs/specs/a-small.spec.md"
    big = "docs/specs/z-big.spec.md"
    text = (tmp_path / SPEC_PATH).read_text(encoding="utf-8")
    (tmp_path / SPEC_PATH).unlink()
    (tmp_path / small).write_text(text.replace("CFG-", "SM-"), encoding="utf-8")
    (tmp_path / big).write_text(_sized(text.replace("CFG-", "BG-"), 401, 30_000), encoding="utf-8")
    hand = tmp_path / "handoff.md"
    hand.write_text(hand.read_text(encoding="utf-8").replace(
        f"- `{SPEC_PATH}`: new", f"- `{small}`: new\n- `{big}`: new"), encoding="utf-8")
    budget = _named(_discovery(tmp_path), "ts-dis-budget")
    assert [(f.status, f.place) for f in budget] == [("fail", big), ("pass", small)]
    _copy(FIXTURE, tmp_path / "none")
    (tmp_path / "none" / SPEC_PATH).unlink()
    (tmp_path / "none" / "handoff.md").write_text(
        "# Hand-off: T\n\n## Problem\n\nx\n\n## Gaps closed\n\n- none\n\n## Changed documents\n\n- none\n\n"
        "## Decisions\n\n- none\n\n## Open questions\n\n- None\n", encoding="utf-8")
    assert [f.status for f in _named(_discovery(tmp_path / "none"), "ts-dis-budget")] == ["n_a"]


def _record(work: Path, size: int) -> Any:
    _copy(DISCOVERY / "must-pass" / "4-new-decision", work)
    path = work / RECORD
    text = path.read_text(encoding="utf-8")
    pad = size - len(text.encode("utf-8")) - 2
    assert pad > 0
    path.write_text(text.replace("## Consequences\n", "## Consequences\n\n" + "x" * pad + "\n", 1), encoding="utf-8")
    assert path.stat().st_size == size
    return _discovery(work)


def test_a_record_at_and_one_over_ten_kilobytes_reports_its_bytes(tmp_path: Path) -> None:
    # DIS-AC7, AC 1, AC 4
    res = _record(tmp_path / "at", 10_240)
    lead = _named(res, "ts-dis-adrlead")
    assert [f.status for f in lead] == ["pass"] and "10,240 bytes within 10,240" in lead[0].message
    assert res.result != "FAIL", res.evidence
    res = _record(tmp_path / "over", 10_241)
    lead = _named(res, "ts-dis-adrlead")
    assert [f.status for f in lead] == ["maybe"] and "10,241 bytes over 10,240" in lead[0].message
    assert res.result != "FAIL", res.evidence
    none = _discovery(_copy(FIXTURE, tmp_path / "none"))  # a run that wrote no record is not measured
    assert [f.status for f in _named(none, "ts-dis-adrlead")] == ["n_a"]
    # an accepted record (the base holds it) that gained only a pointer line, however large, gets no size finding
    work = tmp_path / "accepted"
    work.mkdir()
    old = "docs/adr/the-older-choice.adr.md"
    text = ("# The older choice\n\n## Context\n\n" + "x" * 10_500 + "\n\n## Decision\n\nUse the older way.\n")
    (work / "docs/adr").mkdir(parents=True)
    (work / old).write_text(text, encoding="utf-8")
    for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "base")):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=work, check=True,
                       capture_output=True)
    base = subprocess.run(["git", "rev-parse", "HEAD"], cwd=work, check=True, capture_output=True,
                          text=True).stdout.strip()
    title, rest = text.split("\n", 1)
    (work / old).write_text(f"{title}\n\nRules now live in `docs/specs/overview.spec.md`.\n{rest}", encoding="utf-8")
    _copy(FIXTURE, work)
    ctx = CheckContext(unit="discovery", workdir=work, request={}, artifacts={"discovery": {"handoff": "handoff.md"}},
                       git=GitFacts(base=base, changed_paths=("handoff.md", old)), allow=SPEC.allow_commands,
                       out_dir=work.parent / "accepted.out", deadline_at=time.monotonic() + 60)
    res = run_check(SPEC.units["discovery"].gate, ctx)[0]
    assert [f.status for f in _named(res, "ts-dis-adrlead")] == ["n_a"]


def test_the_helper_writes_one_form_for_every_unit() -> None:
    # DIS-AC5
    assert fmt.size_line(380, "lines", 400) == "380 lines within 400"
    assert fmt.size_line(10_241, "bytes", 10_240) == "10,241 bytes over 10,240"
    assert fmt.size_line(500, "characters", 500) == "500 characters within 500"


B1 = ("WHEN the tool starts and `tool.toml` does not exist THE tool SHALL print one line to standard error that "
      "names the missing file.")
B2 = "WHEN the tool starts and `tool.toml` does not exist THE tool SHALL exit with code 2."


def _padded(line: str, length: int) -> str:
    return line[:-1] + "x" * (length - len(line)) + "."


def _spec_with(work: Path, edit: Any) -> Any:
    _copy(FIXTURE, work)
    path = work / SPEC_PATH
    path.write_text(edit(path.read_text(encoding="utf-8")), encoding="utf-8")
    return _discovery(work)


def test_a_behaviour_sentence_at_and_one_over_500_characters_reports_its_length(tmp_path: Path) -> None:
    # DIS-AC6, AC 1, AC 4
    res = _spec_with(tmp_path, lambda t: t.replace(B1, _padded(B1, 500)).replace(B2, _padded(B2, 501)))
    wording = _named(res, "ts-dis-wording")
    assert [f.status for f in wording] == ["maybe", "pass"], [f.message for f in wording]
    assert "501 characters over 500" in wording[0].message
    assert "500 characters within 500" in wording[1].message
    assert res.result == "MAYBE", res.evidence


def test_sizes_are_uncapped_and_apart_from_the_other_leads(tmp_path: Path) -> None:
    # DIS-AC6, AC 1
    long_todo = _padded(B1, 520).replace("xxxx", " TODO ", 1)
    res = _spec_with(tmp_path / "two", lambda t: t.replace(B1, long_todo))
    wording = _named(res, "ts-dis-wording")
    assert [f.status for f in wording] == ["maybe", "maybe", "pass"]
    said = " ".join(f.message for f in wording)
    assert "over 500" in said and "`TODO`" in said
    extra = "\n".join(f"WHEN event {i} happens THE tool SHALL do result {i}." for i in range(10))
    res = _spec_with(tmp_path / "many",
                     lambda t: t.replace("\n## Acceptance criteria", f"\n{extra}\n\n## Acceptance criteria"))
    sizes = [f for f in _named(res, "ts-dis-wording") if "characters within 500" in f.message]
    assert len(sizes) == 12
    res = _spec_with(tmp_path / "none", lambda t: t.replace("WHEN the tool", "Whenever the tool"))
    wording = _named(res, "ts-dis-wording")
    assert [f.status for f in wording] == ["pass"] and "characters" not in wording[0].message
    _copy(FIXTURE, tmp_path / "nospec")
    (tmp_path / "nospec" / SPEC_PATH).unlink()
    (tmp_path / "nospec" / "handoff.md").write_text(
        "# Hand-off: T\n\n## Problem\n\nx\n\n## Gaps closed\n\n- none\n\n## Changed documents\n\n- none\n\n"
        "## Decisions\n\n- none\n\n## Open questions\n\n- None\n", encoding="utf-8")
    assert [f.status for f in _named(_discovery(tmp_path / "nospec"), "ts-dis-wording")] == ["n_a"]
    work = tmp_path / "preview"
    work.mkdir()
    git = ["git", "-c", "user.name=t", "-c", "user.email=t@t"]
    (work / "README.md").write_text("base\n", encoding="utf-8")
    for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "-m", "base")):
        subprocess.run([*git, *args], cwd=work, check=True, capture_output=True)
    base = subprocess.run([*git, "rev-parse", "HEAD"], cwd=work, check=True, capture_output=True,
                          text=True).stdout.strip()
    _copy(FIXTURE, work)
    hand = "docs/tasks/i1.handoff.md"
    (work / hand).parent.mkdir(parents=True)
    (work / "handoff.md").rename(work / hand)

    def run(preview: bool) -> list[Any]:
        arts = {} if preview else {"handoff": hand}
        ctx = CheckContext(unit="discovery", workdir=work, request={"task_id": "i1"}, artifacts={"discovery": arts},
                           git=GitFacts(base=base, changed_paths=(hand, SPEC_PATH)), allow=SPEC.allow_commands,
                           out_dir=work.parent / f"preview{preview}.out", deadline_at=time.monotonic() + 60,
                           preview=preview)
        return _named(run_check(SPEC.units["discovery"].gate, ctx)[0], "ts-dis-wording")

    gate, preview = run(False), run(True)
    key = lambda f: (f.status, f.place, f.message)  # noqa: E731
    assert len(gate) == 2 and sorted(map(key, preview)) == sorted(map(key, gate))
