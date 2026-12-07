"""The proposal judge opens what its criteria name, is asked again once, and a refusal records why
(PJG-AC1 to PJG-AC10, GRD-AC11; task m3 AC 1 to AC 4). Stand-in `claude` only, no model call."""

from __future__ import annotations

import dataclasses
import json
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import EventSink, SessionRequest, SessionResult
from tempergraph.executors.binding import BindingTable
from tempergraph.executors.claude import ClaudeExecutor
from tempergraph.executors.standins import ScriptedExecutor, answer, standin
from tempergraph.improve import proposals as prp
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .fixtures import streams as S
from .fixtures.packages import minimal_package
from .test_judge_reread import block
from .test_proposals import CLUSTER, PROMPT, RULE, git, lessons

MET3 = block([("MET", False, ""), ("MET", False, ""), ("MET", False, "")])


@pytest.fixture
def world(repo: Path) -> Path:
    root = minimal_package(repo / "workflows")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "package")
    return root


def filler(lines: int) -> str:
    """Template lines with no digit (a digit reads as a literal of a run, PRP-B3), each one of its own."""
    words = ["amber", "birch", "cedar", "dune", "elm", "fern", "grove", "heath", "iris", "juniper"]
    return "".join(f"Rule {words[n % 10]} {words[n // 10 % 10]} {words[n // 100 % 10]} keeps each entry tied "
                   "to the change it describes.\n" for n in range(lines))


def proposer(judges: list[Any], template: str = PROMPT) -> ScriptedExecutor:
    """A proposer step that rewrites the draft template, then the scripted judge replies."""

    def step(req: SessionRequest) -> SessionResult:
        (req.workdir / "prompts/draft.md").write_text(template)
        return answer(f"Changed the template.\nRULE: {RULE}")

    return standin("claude", steps=[step], judges=judges)


def judged(repo: Path, pkg: Path, ex: ScriptedExecutor) -> dict[str, Any]:
    return prp.propose(state_root_path(repo), load(pkg), CLUSTER, ex)


def judge_requests(ex: ScriptedExecutor) -> list[SessionRequest]:
    return [c.request for c in ex.calls if c.request.kind != "step"]


def reading(seen: dict[str, Any], text: str = MET3) -> Callable[[SessionRequest], SessionResult]:
    """A judge reply that is a function of its request: it opens what the request lets it open."""

    def reply(req: SessionRequest) -> SessionResult:
        root = Path(req.read_roots[0])
        seen["req"] = req
        seen["draft"] = (req.workdir / "prompts/draft.md").read_text()
        seen["other"] = (req.workdir / "judges/draft.md").read_text()
        seen["patch"] = (root / "patch.diff").read_text()
        seen["measures"] = json.loads((root / "measures.json").read_text())
        return answer(text)

    return reply


def test_pjg_ac1_the_judge_opens_a_rewritten_file_as_changed_and_another_file_as_held(
        repo: Path, world: Path) -> None:
    # PJG-AC1 (PJG-B1), task AC 1, AC 4
    seen: dict[str, Any] = {}
    rec = judged(repo, world, proposer([reading(seen)]))
    assert rec["state"] == "drafted"
    assert seen["draft"] == PROMPT
    assert seen["other"] == (world / "judges/draft.md").read_text()


def test_pjg_ac2_the_judge_opens_the_whole_patch_and_the_measures_of_a_change(repo: Path, world: Path) -> None:
    # PJG-AC2 (PJG-B2), task AC 1, AC 4
    big = PROMPT + filler(1500)
    assert len(big) > 100_000
    seen: dict[str, Any] = {}
    rec = judged(repo, world, proposer([reading(seen)], big))
    assert rec["state"] == "drafted", rec.get("refusal")
    assert len(rec["patch"]) > 100_000
    assert seen["patch"] == rec["patch"]
    assert seen["measures"] == json.loads(json.dumps(rec["measures"]))
    (member,) = [m for f, m in seen["measures"].items() if f.endswith("draft.md")]
    assert member["before"] and member["after"] and member["before"] != member["after"]


def test_pjg_ac2_a_change_that_alters_no_model_facing_text_leaves_the_measures_empty(
        repo: Path, world: Path) -> None:
    # PJG-AC2 (PJG-B2), task AC 1, AC 4: a lessons file is no model-facing text file of the package
    def step(req: SessionRequest) -> SessionResult:
        (req.workdir / "lessons").mkdir(exist_ok=True)
        (req.workdir / "lessons/draft.json").write_text(lessons("Read each change before its entry."))
        return answer(f"Changed.\nRULE: {RULE}")

    seen: dict[str, Any] = {}
    ex = standin("claude", steps=[step], judges=[reading(seen)])
    rec = judged(repo, world, ex)
    assert rec["state"] == "drafted", rec.get("refusal")
    assert seen["measures"] == {}


def test_pjg_ac3_the_request_names_the_package_folder_and_one_read_root_outside_it(
        repo: Path, world: Path) -> None:
    # PJG-AC3 (PJG-B3), GRD-AC11, task AC 1, AC 4
    ex = proposer([answer(MET3)])
    rec = judged(repo, world, ex)
    (req,) = judge_requests(ex)
    work = (Path(rec["worktree"]) / world.relative_to(repo)).resolve()
    assert req.plugin_dir is None
    assert Path(req.workdir).resolve() == work
    assert len(req.read_roots) == 1
    root = Path(req.read_roots[0]).resolve()
    state = state_root_path(repo).resolve()
    assert root != state and state not in root.parents and root not in state.parents
    assert root not in (work, *work.parents) and work not in root.parents


def test_pjg_ac4_the_patch_and_the_commit_hold_the_proposers_change_alone(repo: Path, world: Path) -> None:
    # PJG-AC4 (PJG-B3), task AC 1, AC 4
    seen: dict[str, Any] = {}
    rec = judged(repo, world, proposer([reading(seen)]))
    assert rec["state"] == "drafted" and seen["patch"]
    assert re.findall(r"^diff --git a/(\S+)", rec["patch"], re.M) == ["prompts/draft.md"]
    shown = git(repo, "show", "--name-only", "--format=", rec["branch"]).split()
    assert shown == [f"{world.relative_to(repo).as_posix()}/prompts/draft.md"]
    assert git(Path(rec["worktree"]), "status", "--porcelain") == ""


def test_pjg_ac5_the_prompt_names_the_folder_the_files_and_the_relative_paths(repo: Path, world: Path) -> None:
    # PJG-AC5 (PJG-B4), task AC 1, AC 4
    ex = proposer([answer(MET3)])
    rec = judged(repo, world, ex)
    (req,) = judge_requests(ex)
    root = Path(req.read_roots[0])
    work = Path(req.workdir).resolve()
    for needed in (str(work), str(root / "patch.diff"), str(root / "measures.json"),
                   "paths of the patch are relative to the package folder"):
        assert needed in req.prompt
    assert root == root.resolve()  # the read rule resolves symlinks, so the prompt names the resolved paths
    assert "characters omitted" not in req.prompt  # a short patch is not cut
    assert rec["patch"] and rec["patch"][:200] in req.prompt


def test_pjg_ac5_a_cut_copy_of_the_patch_says_how_much_was_left_out(repo: Path, world: Path) -> None:
    # PJG-AC5 (PJG-B4), task AC 1, AC 4
    long = PROMPT + filler(300)
    ex = proposer([answer(MET3)], long)
    rec = judged(repo, world, ex)
    assert rec["state"] == "drafted" and len(rec["patch"]) > 20_000
    (req,) = judge_requests(ex)
    omitted = len(rec["patch"]) - 20_000
    assert f"{omitted} characters omitted" in req.prompt and "patch.diff" in req.prompt


def test_pjg_ac6_reads_inside_the_package_and_the_read_root_are_served_and_one_outside_is_refused(
        repo: Path, world: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PJG-AC6 (PJG-B1, PJG-B3; GRD-B12), task AC 1, AC 4
    ex = proposer([answer(MET3)])
    rec = judged(repo, world, ex)
    call = next(c for c in ex.calls if c.request.kind != "step")
    req = call.request
    root = Path(req.read_roots[0])
    root.mkdir(parents=True, exist_ok=True)
    outside = Path(rec["worktree"]) / "outside.txt"
    paths = ["prompts/draft.md", str(root / "patch.diff"), str(outside)]
    lines = [S.init(), *({"call": {"tool": "Read", "path": p, "id": f"c-{n}"}} for n, p in enumerate(paths)),
             S.text("ok"), S.result()]
    S.fake_claude(tmp_path, monkeypatch, {"lines": lines})
    sent = dataclasses.replace(req, session_dir=tmp_path / "sess")
    res = ClaudeExecutor(bindings=BindingTable()).run_judge(sent, call.views, EventSink())  # type: ignore[arg-type]
    assert [c.ok for c in res.tool_calls] == [True, True, False]
    assert res.denied == ("Read",)


# -- the second session (PJG-B5 to PJG-B7) and the record of the reading (PJG-B8, PJG-B9) -----------------------------

IDS = [c.id for c in prp.JUDGE_CRITERIA]
UNREAD = block([("MET", False, ""), ("MET", False, ""), ("PARTIAL", True, "open prompts/draft.md lines 1-9")],
               summary="did not open the template")


def statuses(*words: str) -> list[dict[str, Any]]:
    return [{"n": n, "id": IDS[n - 1], "status": w} for n, w in enumerate(words, 1)]


def test_pjg_ac7_and_ac8_an_unread_grade_gets_one_more_session_and_the_second_answer_passes(
        repo: Path, world: Path) -> None:
    # PJG-AC7 (PJG-B5), PJG-AC8 (PJG-B6), task AC 2, AC 4
    ex = proposer([answer(UNREAD, denied=("Read", "Grep")), answer(MET3)])
    rec = judged(repo, world, ex)
    first, second = judge_requests(ex)
    assert [c.request.kind for c in ex.calls] == ["step", "judge", "judge_reread"]
    assert second.workdir == first.workdir and second.read_roots == first.read_roots and first.read_roots
    assert "open prompts/draft.md lines 1-9" in second.prompt and "did not open the template" in second.prompt
    assert rec["state"] == "drafted" and rec["refusal"] is None
    assert git(repo, "log", "-1", "--format=%s", rec["branch"]).startswith("improve(release-notes)")
    assert rec["spend"]["sessions"] == 3


def test_pjg_ac8_a_second_answer_that_fails_a_criterion_refuses_with_its_statuses(repo: Path, world: Path) -> None:
    # PJG-AC8 (PJG-B6), task AC 2, AC 4
    second = block([("MET", False, ""), ("MET", False, ""), ("UNMET", False, "write it")], summary="the second")
    rec = judged(repo, world, proposer([answer(UNREAD, denied=("Read",)), answer(second)]))
    assert rec["state"] == "refused" and rec["refusal"] == "judge_not_met"
    assert rec["judge"]["statuses"] == statuses("MET", "MET", "UNMET")
    assert rec["judge"]["summary"] == "the second"


def test_pjg_ac7_a_failing_criterion_beside_an_unread_one_starts_no_second_session(repo: Path, world: Path) -> None:
    # PJG-AC7 (PJG-B5), task AC 2, AC 4
    first = block([("MET", False, ""), ("UNMET", False, "write it"), ("PARTIAL", True, "open prompts/draft.md")])
    ex = proposer([answer(first)])
    rec = judged(repo, world, ex)
    assert [c.request.kind for c in ex.calls] == ["step", "judge"]
    assert rec["state"] == "refused" and rec["refusal"] == "judge_not_met"
    assert rec["spend"]["sessions"] == 2


@pytest.mark.parametrize("second, state, refusal", [
    (block([("MET", False, ""), ("MET", False, ""), ("MET", False, "")], gap=True, gap_unread=True,
           summary="open it"), "drafted", None),
    (block([("MET", False, ""), ("MET", False, ""), ("PARTIAL", True, "open prompts/draft.md")]),
     "refused", "judge_not_met"),
], ids=["gap", "unread"])
def test_pjg_ac9_a_second_answer_that_is_unread_starts_no_third_session(
        repo: Path, world: Path, second: str, state: str, refusal: str | None) -> None:
    # PJG-AC9 (PJG-B7), task AC 1: the verdict of the second answer comes from its grades alone
    ex = proposer([answer(UNREAD), answer(second)])
    rec = judged(repo, world, ex)
    assert [c.request.kind for c in ex.calls] == ["step", "judge", "judge_reread"]
    assert rec["state"] == state and rec["refusal"] == refusal


def test_pjg_ac8_a_second_answer_with_no_judgement_block_escalates(repo: Path, world: Path) -> None:
    # PJG-AC8 (PJG-B6, PJG-B8), PJG-AC9 (PJG-B7), task AC 2, AC 4
    ex = proposer([answer(UNREAD), answer("I could not finish.")])
    rec = judged(repo, world, ex)
    assert [c.request.kind for c in ex.calls] == ["step", "judge", "judge_reread"]
    assert rec["refusal"] == "judge_not_met" and rec["judge"]["verdict"] == "ESCALATE"
    assert rec["judge"]["statuses"] == [] and rec["judge"]["summary"] == ""


def shown(repo: Path, rec: dict[str, Any]) -> dict[str, Any]:
    from .test_cli import cli

    code, doc, err = cli(repo, None, "improve", "show", rec["proposal_id"])
    assert code == 0, err
    return dict(doc)


def test_pjg_ac10_improve_show_prints_the_statuses_summary_and_every_refused_call(repo: Path, world: Path) -> None:
    # PJG-AC10 (PJG-B8, PJG-B9), task AC 3, AC 4
    second = block([("MET", False, ""), ("MET", False, ""), ("UNMET", False, "write it")], summary="the second")
    ex = proposer([answer(UNREAD, denied=("Read", "Grep")), answer(second, denied=("Glob",))])
    doc = shown(repo, judged(repo, world, ex))
    assert doc["refusal"] == "judge_not_met"
    assert doc["judge"] == {"verdict": "RETRY", "statuses": statuses("MET", "MET", "UNMET"), "summary": "the second",
                            "denied": ["Read", "Grep", "Glob"]}


def test_pjg_ac10_the_kept_summary_is_one_scrubbed_line(repo: Path, world: Path) -> None:
    # PJG-AC10 (PJG-B8; SEC-B8), task AC 3 (#394): the judge's words are a model's text and are persisted
    token = "ghp_" + "a1B2c3D4e5" * 4
    said = block([("MET", False, ""), ("UNMET", False, "say it"), ("MET", False, "")],
                 summary=f"the rule is one run's\nsee {token}")
    doc = shown(repo, judged(repo, world, proposer([answer(said)])))
    assert doc["refusal"] == "judge_not_met"
    assert doc["judge"]["summary"] == "the rule is one run's see [redacted]"


def test_pjg_ac10_a_judge_with_no_judgement_block_prints_an_escalation_with_nothing_graded(
        repo: Path, world: Path) -> None:
    # PJG-AC10 (PJG-B8), task AC 3, AC 4
    doc = shown(repo, judged(repo, world, proposer([answer("no block here")])))
    assert doc["judge"] == {"verdict": "ESCALATE", "statuses": [], "summary": "", "denied": []}


def test_pjg_ac10_a_proposal_refused_before_its_judge_ran_prints_no_judge(repo: Path, world: Path) -> None:
    # PJG-AC10 (PJG-B8), task AC 3, AC 4
    def step(req: SessionRequest) -> SessionResult:
        (req.workdir / "prompts/draft.md").write_text(PROMPT)
        (req.workdir.parent / "README.md").write_text("changed\n")
        return answer(f"Changed.\nRULE: {RULE}")

    ex = standin("claude", steps=[step], judges=[])
    rec = judged(repo, world, ex)
    assert rec["refusal"] == "outside_package"
    assert "judge" not in shown(repo, rec)


def test_pjg_ac10_a_drafted_proposal_whose_judge_was_refused_nothing_holds_an_empty_denied(
        repo: Path, world: Path) -> None:
    # PJG-AC10 (PJG-B9), task AC 3, AC 4
    doc = shown(repo, judged(repo, world, proposer([answer(MET3)])))
    assert doc["state"] == "drafted" and doc["judge"]["denied"] == []
    assert doc["judge"]["statuses"] == statuses("MET", "MET", "MET")


def test_pjg_ac11_a_judge_folder_that_cannot_be_written_refuses_the_proposal_with_its_error(
        repo: Path, world: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # PJG-AC11 (PJG-B10), #394: no drafted record is left that no judge read
    real = Path.write_text

    def full(self: Path, *args: Any, **kwargs: Any) -> int:
        if self.name == prp.JUDGE_PATCH_FILE:
            raise OSError(28, "No space left on device")
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "write_text", full)
    ex = proposer([answer(MET3)])
    with pytest.raises(prp.ProposalError, match="judge folder"):
        judged(repo, world, ex)
    monkeypatch.undo()
    assert judge_requests(ex) == []
    (rec,) = prp._saved(state_root_path(repo), load(world).name)
    assert (rec["state"], rec["refusal"], rec["judge_error"]) == ("refused", "judge_not_run", "OSError")
    doc = shown(repo, rec)
    assert doc["refusal"] == "judge_not_run" and "judge" not in doc  # PJG-B8: no judge ran, so no `judge` field
