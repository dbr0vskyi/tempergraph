"""Admission of a step on `antigravity` at preflight and the weaker line (EAD-AC1 to EAD-AC5, EAM-AC5; AC 3, AC 4, AC 10).

Preflight runs against a registry that holds the real executor on the stand-in `agy`; no test starts the real tool.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any

import pytest

from tempergraph.api import Gate, Judge, Step, Workflow
from tempergraph.api import Routing as _Routing
from tempergraph.constants import ExitCode
from tempergraph.contracts import SessionOptions
from tempergraph.executors.antigravity_command import CommandRefusal, antigravity_command
from tempergraph.executors.antigravity_executor import AntigravityExecutor
from tempergraph.executors.preflight import preflight
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.observe.detail import detail
from tempergraph.run.runner import start
from tempergraph.store.layout import state_root_path

from .fixtures.workflows import crit, named
from .test_run import MET, NO_SLEEP, judge, records

FIXTURES = Path(__file__).parent / "fixtures" / "agy"
STANDIN = FIXTURES / "standin_agy.py"
LISTING = FIXTURES / "listing" / "models.txt"
CLEAN = FIXTURES / "observed" / "s01-init-text.jsonl"


class Rig:
    def __init__(self, tmp_path: Path, mp: pytest.MonkeyPatch) -> None:
        self.tmp, self.mp = tmp_path, mp
        self.binary = tmp_path / "bin" / "agy"
        self.binary.parent.mkdir()
        self.binary.write_text(f"#!{sys.executable}\n" + STANDIN.read_text(encoding="utf-8"), encoding="utf-8")
        self.binary.chmod(0o755)
        self.log = tmp_path / "standin.log.json"
        mp.setenv("STANDIN_AGY_MODELS", str(LISTING))
        mp.setenv("STANDIN_AGY_LOG", str(self.log))
        mp.setenv("STANDIN_AGY_STREAM", str(CLEAN))

    def registry(self, **bindings: str) -> Registry:
        reg = Registry()
        reg.register(standin("claude"))
        reg.register(AntigravityExecutor(binary=str(self.binary), bindings=bindings, grace_s=1.0))
        return reg


@pytest.fixture
def rig(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Rig:
    return Rig(tmp_path, monkeypatch)


def spec_of(tools: list[str], *, executor: str = "antigravity", model: str | None = "small",
            effort: str | None = None, judge_executor: str | None = None, commands: list[str] | None = None,
            fallback: str | None = None) -> Any:
    options = SessionOptions(effort=effort, fallback_alias=fallback) if effort or fallback else None  # type: ignore[arg-type]
    step = Step(prompt="Look at {request}", tools=tools, commands=commands or [], executor=executor, model=model,
                session_options=options,
                gate=Gate(judge=Judge(stance="Verify.", executor=judge_executor), criteria=[crit("c1")]))
    return named(Workflow(order=["look"], units={"look": step}, issue_repository="acme/notes",
                          routing=_Routing(description="Look at a file")))


def begin(repo: Path, rig: Rig, spec: Any, task: str) -> Any:
    reg = rig.registry()
    reg.register(standin("claude", judges=[judge(MET)]))
    return start(spec, task, {"request": "a.txt"}, repo, reg, NO_SLEEP)


def words(rep: Any) -> list[str]:
    return [f.code for f in rep.refusals]


def refusal(rep: Any, word: str) -> Any:
    (found,) = [f for f in rep.refusals if f.code == word]
    return found


@pytest.mark.parametrize("tools", [["read"], ["search"], ["list"], ["web_fetch"], ["web_search"], ["read", "search"]])
def test_a_reading_step_is_admitted_EAD_AC1(rig: Rig, tools: list[str]) -> None:
    # EAD-AC1
    rep = preflight(spec_of(tools), rig.registry())
    assert rep.ok, rep.refusals
    assert not rig.log.exists()  # no session was started


@pytest.mark.parametrize(("tools", "word", "named_tool"), [
    (["read", "edit"], "not_read_only", "edit"), (["write"], "not_read_only", "write"),
    (["read", "shell"], "not_read_only", "shell"),
    (["subagent"], "capability_unmapped", "subagent"), (["skill:p:x"], "capability_unmapped", "skill:p:x"),
    (["mcp:srv"], "capability_unmapped", "mcp:srv"),
])
def test_a_writing_or_unmapped_capability_is_refused_with_one_line_EAD_AC1_EAD_AC3(
        rig: Rig, tools: list[str], word: str, named_tool: str) -> None:
    rep = preflight(spec_of(tools, commands=["pytest"] if "shell" in tools else None), rig.registry())
    assert not rep.ok
    msg = refusal(rep, word).message
    assert "look" in msg and "antigravity" in msg and named_tool in msg and "\n" not in msg
    assert not rig.log.exists()


def test_a_confinement_requirement_is_refused_and_none_is_not_EAD_AC2_EAD_AC3(rig: Rig) -> None:
    # EAD-AC2
    for tools in (["read"], ["web_fetch"]):  # also a step that declares none of edit, write, shell
        rep = preflight(spec_of(tools), rig.registry(), enforce_tools=True)
        assert "confinement_unavailable" in words(rep)
        assert "\n" not in refusal(rep, "confinement_unavailable").message
    assert "confinement_unavailable" not in words(preflight(spec_of(["read"]), rig.registry()))


def test_a_judge_on_antigravity_is_refused_EAD_AC3(rig: Rig) -> None:
    # EAD-AC3
    rep = preflight(spec_of(["read"], judge_executor="antigravity"), rig.registry())
    assert "restricts_judge_tools" in words(rep)
    msg = refusal(rep, "restricts_judge_tools").message
    assert "look" in msg and "antigravity" in msg and "\n" not in msg


def test_a_missing_tool_and_a_signed_out_tool_are_refused_EAD_AC3(rig: Rig) -> None:
    rig.binary.rename(rig.binary.with_name("other"))
    gone = preflight(spec_of(["read"]), rig.registry())
    assert "missing" in words(gone) and "\n" not in refusal(gone, "missing").message
    rig.binary.with_name("other").rename(rig.binary)
    rig.mp.setenv("STANDIN_AGY_SIGNED_OUT", "1")
    out = preflight(spec_of(["read"]), rig.registry())
    assert "signed_out" in words(out) and "\n" not in refusal(out, "signed_out").message


@pytest.mark.parametrize(("bindings", "effort", "word"), [
    ({"small": "claude-sonnet-x"}, None, "model_family"), ({"small": "other-1"}, None, "model_family"),
    ({"small": "gemini-9-none"}, None, "model_unlisted"), ({}, "max", "effort_unlisted"),
])
def test_a_model_the_tool_cannot_run_is_refused_EAD_AC3(rig: Rig, bindings: dict[str, str], effort: str | None,
                                                         word: str) -> None:
    # AC 10: a model of another family, an unlisted model or an unlisted effort is refused at preflight
    rep = preflight(spec_of(["read"], effort=effort), rig.registry(**bindings))
    msg = refusal(rep, word).message
    assert "look" in msg and "antigravity" in msg and "\n" not in msg
    assert preflight(spec_of(["read"], model="inherit"), rig.registry(**bindings)).ok


def council_of(*, member: str = "antigravity", chair: str = "claude", model: str | None = None) -> Any:
    from tempergraph.api import Chair, Council, Member

    unit = Council(question="Which design?",
                   members=[Member(name="a", executor="claude"),
                            Member(name="b", executor=member, model=model, tools=["read"])],
                   chair=Chair(executor=chair), gate=Gate(judge=Judge(stance="Verify.", executor="claude"),
                                                         criteria=[crit("c1")]))
    return named(Workflow(order=["decide"], units={"decide": unit}, issue_repository="acme/notes",
                          routing=_Routing(description="Decide a design")))


def test_every_session_of_a_unit_on_antigravity_is_admitted_alike_a_council_member_and_the_chair_EAD_AC3(
        rig: Rig) -> None:
    # EAD-AC3: a council member or the chair on `antigravity` gets the same refusals, before any session starts
    ok = preflight(council_of(), rig.registry())
    assert ok.ok, ok.refusals
    (weak,) = [f for f in ok.warnings if f.code == "executor-weaker"]  # one line for the unit, as for a step
    assert weak.unit == "decide" and "antigravity" in weak.message
    assert not [f for f in preflight(council_of(member="claude"), rig.registry()).warnings
                if f.code == "executor-weaker"]  # a council on claude has none
    member = preflight(council_of(), rig.registry(), enforce_tools=True)
    assert "member 'b'" in refusal(member, "confinement_unavailable").message
    chair = preflight(council_of(member="claude", chair="antigravity"), rig.registry(), enforce_tools=True)
    assert "the chair" in refusal(chair, "confinement_unavailable").message  # also a session that declares no tool
    unlisted = preflight(council_of(model="small"), rig.registry(small="gemini-9-none"))
    assert "member 'b'" in refusal(unlisted, "model_unlisted").message
    assert not rig.log.exists()  # no session was started


def test_a_contest_slot_on_antigravity_is_admitted_like_a_step_EAD_AC3(rig: Rig) -> None:
    # EAD-AC3: the slot that names the executor itself is refused for a writing capability as a step is
    from tempergraph.api import Contest, Slot

    def contested(tools: list[str]) -> Any:
        step = Step(prompt="Look at {request}", tools=tools, executor="claude", model="small",
                    gate=Gate(judge=Judge(stance="Verify.", executor="claude"), criteria=[crit("c1")]))
        return named(Workflow(order=["look"], units={"look": Contest(step=step, slots=[
            Slot("a"), Slot("b", executor="antigravity")])}, issue_repository="acme/notes",
            routing=_Routing(description="Look at a file")))

    assert preflight(contested(["read"]), rig.registry()).ok
    rep = preflight(contested(["read", "edit"]), rig.registry())
    assert "slot 'b'" in refusal(rep, "not_read_only").message


@pytest.mark.parametrize("alias", ["small", "medium", "large"])
def test_an_unlisted_slug_is_refused_naming_the_alias_EAG_AC10(rig: Rig, alias: str) -> None:
    # EAG-B15: a binding of an alias to a slug the tool does not list exits 2 with `model_unlisted` naming the alias
    rep = preflight(spec_of(["read"], model=alias), rig.registry(**{alias: "gemini-9-none"}))
    assert not rep.ok
    msg = refusal(rep, "model_unlisted").message
    assert f"alias {alias}" in msg and "gemini-9-none" in msg and "\n" not in msg


@pytest.mark.parametrize(("alias", "fallback", "bound", "word", "family"), [
    ("antigravity:pick", None, "claude-sonnet-x", "model_family", "claude"),
    ("antigravity:pick", None, "other-1", "model_family", "unknown"),
    ("small", "antigravity:spare", "claude-sonnet-x", "model_family", "claude"),
    ("small", "antigravity:spare", "other-1", "model_family", "unknown"),
    ("antigravity:pick", None, "gemini-9-none", "model_unlisted", None),
])
def test_an_alias_and_a_fallback_alias_of_another_family_are_refused_EAM_AC2(
        rig: Rig, alias: str, fallback: str | None, bound: str, word: str, family: str | None) -> None:
    name = fallback or alias
    rep = preflight(spec_of(["read"], model=alias, fallback=fallback), rig.registry(**{name: bound}))
    assert not rep.ok
    msg = refusal(rep, word).message
    assert "\n" not in msg and (family is None or family in msg)
    listed = preflight(spec_of(["read"], model=alias, fallback=fallback), rig.registry(**{name: "gemini-helium-low"}))
    assert not {"model_family", "model_unlisted"} & set(words(listed))
    assert fallback is not None or listed.ok  # the executor takes no fallback option: that refusal is its own word


def test_the_bindings_file_rows_are_read_and_a_rename_to_a_listed_gemini_name_is_not_refused_EAM_AC2(
        rig: Rig, tmp_path: Path) -> None:
    home = tmp_path / "home"
    (home / "config").mkdir(parents=True)
    rig.mp.setenv("TEMPERGRAPH_HOME", str(home))

    def registry(row: dict[str, Any]) -> Registry:
        (home / "config" / "bindings.json").write_text(
            json.dumps({"schema_version": 1, "bindings": [{"executor": "antigravity", **row}]}), encoding="utf-8")
        reg = Registry()
        reg.register(standin("claude"))
        reg.register(AntigravityExecutor(binary=str(rig.binary), grace_s=1.0))  # no table given: the file is read
        return reg

    bad = preflight(spec_of(["read"], model="large"), registry({"tiers": {"large": "claude-opus-x"}}))
    assert "claude" in refusal(bad, "model_family").message
    odd = preflight(spec_of(["read"], model="antigravity:pick"), registry({"aliases": {"pick": "other-1"}}))
    assert "unknown" in refusal(odd, "model_family").message
    renamed = {"tiers": {"large": "gemini-4-neon-high"}, "aliases": {"pick": "gemini-helium-low"}}
    assert preflight(spec_of(["read"], model="large"), registry(renamed)).ok
    assert preflight(spec_of(["read"], model="antigravity:pick"), registry(renamed)).ok
    unbound = preflight(spec_of(["read"], model="antigravity:none"), registry(renamed))
    assert "alias-unbound" in words(unbound)  # a name the table does not hold binds nothing


@pytest.mark.parametrize("version", ["1.6.1", "1.6.4"])
def test_a_version_outside_the_range_warns_and_names_it_EAD_AC3(rig: Rig, version: str) -> None:
    # EAD-AC3
    rig.mp.setenv("STANDIN_AGY_VERSION", version)
    rep = preflight(spec_of(["read"]), rig.registry())
    assert rep.ok
    (warn,) = [f for f in rep.warnings if f.code == "executor-version-untested"]
    assert "1.6.0" in warn.message and version in warn.message
    rig.mp.setenv("STANDIN_AGY_VERSION", "1.6.0")
    assert not [f for f in preflight(spec_of(["read"]), rig.registry()).warnings
                if f.code == "executor-version-untested"]


def check_by_cli(rig: Rig, repo: Path, spec: Any, *words: str) -> tuple[int, Any]:
    """`run --check` with the operator's own setting choosing `antigravity` for the unit `look`; the stand-in `agy` is
    the one first on `PATH`."""
    from .test_antigravity_optin import cli

    rig.mp.setenv("PATH", f"{rig.binary.parent}{os.pathsep}{os.environ.get('PATH', '')}")
    code, doc, err = cli(repo, spec, "run", "demo", "a.txt", "--check", "--set", "look.executor=antigravity", *words)
    assert doc is not None, err
    return code, doc


@pytest.mark.parametrize(("tools", "words", "word"), [
    (["read", "edit"], [], "not_read_only"), (["write"], [], "not_read_only"),
    (["subagent"], [], "capability_unmapped"),
    (["read"], ["--enforce-tools"], "confinement_unavailable"),
    (["web_fetch"], ["--enforce-tools"], "confinement_unavailable"),
])
def test_a_check_that_the_operator_set_refuses_by_a_closed_word_at_exit_2_EAD_AC3(
        rig: Rig, repo: Path, tools: list[str], words: list[str], word: str) -> None:
    # EAD-AC3, AC 3: through `run --check`, the refusal comes before any session, with one closed word and one line
    code, doc = check_by_cli(rig, repo, spec_of(tools, executor=None), *words)  # type: ignore[arg-type]
    assert code == int(ExitCode.USAGE), doc
    (found,) = [r for r in doc["refusals"] if r["code"] == word]
    assert found["unit"] == "look" and "antigravity" in found["message"] and "\n" not in found["message"]
    assert not rig.log.exists()  # the stand-in was asked for its version and its listing only


@pytest.mark.parametrize(("bound", "effort", "word"), [
    ("gemini-9-none", None, "model_unlisted"), ("claude-sonnet-x", None, "model_family"),
    ("gemini-4-hydrogen-low", "max", "effort_unlisted"),
])
def test_a_model_the_tool_cannot_run_is_refused_through_the_check_EAD_AC3(
        rig: Rig, repo: Path, tmp_path: Path, bound: str, effort: str | None, word: str) -> None:
    # AC 10 through `run --check`: the operator's binding of `small` to a model of another family or one the tool does
    # not list, and an effort it does not list, each exit 2
    home = tmp_path / "home"
    (home / "config").mkdir(parents=True)
    rig.mp.setenv("TEMPERGRAPH_HOME", str(home))
    (home / "config" / "bindings.json").write_text(json.dumps(
        {"schema_version": 1, "bindings": [{"executor": "antigravity", "tiers": {"small": bound}}]}), encoding="utf-8")
    code, doc = check_by_cli(rig, repo, spec_of(["read"], executor=None, effort=effort))  # type: ignore[arg-type]
    assert code == int(ExitCode.USAGE), doc
    (found,) = [r for r in doc["refusals"] if r["code"] == word]
    assert found["unit"] == "look" and "\n" not in found["message"]
    assert not rig.log.exists()


@pytest.mark.parametrize("version", ["1.7.0", "1.5.0"])
def test_a_version_above_and_below_the_range_warns_and_a_writing_step_is_still_refused_EAD_AC11(
        rig: Rig, repo: Path, version: str) -> None:
    # EAD-AC11: a reading unit exits 0 with the version warning; a unit that declares `write` exits 2 with
    # `not_read_only` and no other reason
    rig.mp.setenv("STANDIN_AGY_VERSION", version)
    code, doc = check_by_cli(rig, repo, spec_of(["read"], executor=None))  # type: ignore[arg-type]
    assert code == 0 and not doc["refusals"], doc
    warns = [w for w in doc["warnings"] if w["code"] == "executor-version-untested" and "antigravity" in w["message"]]
    assert len(warns) == 1, warns
    assert "1.6.0" in warns[0]["message"] and version in warns[0]["message"]
    code, doc = check_by_cli(rig, repo, spec_of(["write"], executor=None))  # type: ignore[arg-type]
    assert code == int(ExitCode.USAGE)
    assert [r["code"] for r in doc["refusals"]] == ["not_read_only"]


def test_the_weaker_line_is_in_the_check_output_the_record_and_the_status_EAD_AC4_EAD_AC5_EAM_AC5(
        rig: Rig, repo: Path, tmp_path: Path) -> None:
    # EAD-AC4
    # EAD-AC5
    # EAM-AC5
    # EAM-AC4
    # AC 4: the weaker line names the executor and its unenforced tools, in the check, the record and the status
    rep = preflight(spec_of(["read"]), rig.registry())
    (weak,) = [f for f in rep.warnings if f.code == "executor-weaker"]
    assert weak.unit == "look" and "antigravity" in weak.message and "run_workflow" in weak.message
    assert "outside the workspace" in weak.message and "\n" not in weak.message
    # EAD-AC4: the line holds every `unenforced` entry of the command result for this unit's session
    built = antigravity_command(capabilities=("read",), shell_prefixes=(), in_worktree=False, read_only=True,
                                requires_confinement=False, workspace=".", model=None, effort=None, print_timeout=1)
    assert not isinstance(built, CommandRefusal) and built.unenforced
    assert all(entry in weak.message for entry in built.unenforced)
    assert not [f for f in preflight(spec_of(["read"], executor="claude"), rig.registry()).warnings
                if f.code == "executor-weaker"]  # no unit on claude has one

    stream = tmp_path / "foreign.jsonl"
    stream.write_text(CLEAN.read_text(encoding="utf-8").replace("gemini-4-hydrogen-low", "claude-sonnet-x"),
                      encoding="utf-8")
    rig.mp.setenv("STANDIN_AGY_STREAM", str(stream))
    spec = spec_of(["read"])
    out = begin(repo, rig, spec, "T-1")
    assert out.exit_code is ExitCode.FINISHED, out.message
    # EAD-AC4: the start's own output carries the same line, every entry of it
    started = [w for w in out.warnings if w.startswith("executor-weaker: ")]
    assert len(started) == 1 and all(entry in started[0] for entry in built.unenforced)
    assert started[0] == f"executor-weaker: {weak.message}"
    (run,) = [r for r in records(repo) if r["kind"] == "agent_run" and r["session_key"].endswith(".step")]
    assert run["weaker"] in weak.message
    assert run["family_mismatch"] == {"asked": "gemini", "ran": "claude"}
    assert run["ok"] is True
    doc = detail(state_root_path(repo), spec, "demo/T-1")
    assert doc is not None
    (unit,) = [u for u in doc["units"] if u["name"] == "look"]
    (entry,) = [s for v in unit["visits"] for a in v["attempts"] for s in a["step"]["sessions"]]
    assert entry["weaker"] == run["weaker"] and entry["family_mismatch"] == run["family_mismatch"]
    assert entry["not_shipped"] is True

    rig.mp.setenv("STANDIN_AGY_STREAM", str(CLEAN))  # gemini alone gives no family mark
    clean = begin(repo, rig, spec, "T-2")
    assert clean.exit_code is ExitCode.FINISHED, clean.message
    (plain,) = [r for r in records(repo, "T-2") if r["kind"] == "agent_run" and r["session_key"].endswith(".step")]
    assert "family_mismatch" not in plain
    # EAM-AC4: the record of a run holds the name asked for and the name the stream's `init` line gave
    assert run["model"] == plain["model"] and run["model"].startswith("gemini-")
    assert (run["ran_model"], plain["ran_model"]) == ("claude-sonnet-x", "gemini-4-hydrogen-low")
    bare = tmp_path / "no-model.jsonl"
    bare.write_text(CLEAN.read_text(encoding="utf-8").replace('"model":"gemini-4-hydrogen-low",', ""),
                    encoding="utf-8")
    rig.mp.setenv("STANDIN_AGY_STREAM", str(bare))  # an `init` line that names no model
    none = begin(repo, rig, spec, "T-3")
    assert none.exit_code is ExitCode.FINISHED, none.message
    (unnamed,) = [r for r in records(repo, "T-3") if r["kind"] == "agent_run" and r["session_key"].endswith(".step")]
    assert unnamed["model"] == plain["model"] and "ran_model" not in unnamed
