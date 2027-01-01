"""The proposer's brief: the cluster, the newest cause record as a file, or the statement that none is recorded
(PBR-AC1 to PBR-AC3; PBR-AC4 and the candidate line are proved with the proposal record)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.contracts import SessionRequest, SessionResult
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import analysis
from tempergraph.improve import proposals as prp
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .test_proposals import CLUSTER, PROMPT, RULE, member_finding, pkg  # noqa: F401  (pkg is a fixture)

SECRET = "sk-ant-PLANTED0123456789abcdef"
WF = "release-notes"
MEMBER = {**CLUSTER, "threads": [f"{WF}/W-1"], "findings": ["fp1"], "runs": 3, "distinct_requests": 2,
          "repeat_cost_usd": 1.5}


def put(root: Path, aid: str, at: str, state: str = "recorded", cluster_id: str = "c-1", **body: Any) -> None:
    fields: dict[str, Any] = {"cause": None, "place": None, "remedy_class": None, "evidence": [], "candidates": [],
                              "confidence": None, "sub_causes": []}
    fields.update(body)
    rec = analysis.base_record(analysis_id=aid, workflow=WF, cluster_id=cluster_id, base_version="1", author="person",
                               state=state, refusal="uncited" if state == "refused" else None, spend={}, at=at,
                               **fields)
    analysis.write_record(root, rec)


def recorded_body(**over: Any) -> dict[str, Any]:
    body: dict[str, Any] = {
        "cause": f"The template never says to read the change; key {SECRET} leaked", "place": "prompts/draft.md",
        "remedy_class": "prompt", "evidence": ["run:W-1"], "confidence": 0.8,
        "candidates": [{"files": ["prompts/draft.md"], "change": "Say to read each change first.",
                        "test": "A draft cites its change."},
                       {"files": ["lessons/draft.json"], "change": "Add a lesson about reading.",
                        "test": "The lesson is injected."}],
        "sub_causes": [{"cause": "The lessons file is empty", "place": "lessons/draft.json", "remedy_class": "lessons",
                        "share": 30, "evidence": ["run:W-1"]},
                       {"cause": "The model alias is weak", "place": "environment", "remedy_class": "environment",
                        "share": 20, "evidence": ["run:W-1"]}]}
    body.update(over)
    return body


def scripted(seen: dict[str, Any]) -> Any:
    def step(req: SessionRequest) -> SessionResult:
        seen["prompt"], seen["roots"] = req.prompt, tuple(req.read_roots)
        seen["files"] = {str(p.relative_to(r)): p.read_text() for r in req.read_roots for p in r.rglob("*")
                         if p.is_file() and r.name.endswith(".reading")}
        (req.workdir / "prompts" / "draft.md").write_text(PROMPT)
        return answer(f"Changed the template.\nRULE: {RULE}")

    met = answer("```json\n" + json.dumps({"criteria": [{"n": n, "status": "MET", "evidence": "diff:1"} for n in (1, 2, 3)],
                                           "gap": False, "confidence": 0.75}) + "\n```", tools=("Read",))
    return standin("claude", steps=[step], judges=[met])


def run_proposer(repo: Path, pkg: Path, cluster: dict[str, Any]) -> dict[str, Any]:  # noqa: F811
    root = state_root_path(repo)
    member_finding(root, "W-1", "fp1")
    seen: dict[str, Any] = {}
    prp.propose(root, load(pkg), cluster, scripted(seen))
    return seen


def test_the_prompt_states_the_cluster_pbr_ac1(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC1
    seen = run_proposer(repo, pkg, MEMBER)
    prompt = seen["prompt"]
    assert "cause: retries_spent" in prompt and "side: workflow" in prompt and "unit: draft" in prompt
    assert "runs: 3, distinct requests: 2" in prompt and "$1.50" in prompt


def test_the_prompt_holds_the_gate_design_rules_in_force_pbr_ac6(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC6: a cluster of the producer side and one of the grader side
    from tempergraph import gate_design_rules as gdr

    shipped = gdr.load()
    for side in ("workflow", "grader"):
        prompt = run_proposer(repo, pkg, {**MEMBER, "side": side})["prompt"]
        assert gdr.render_shipped() in prompt, side
        assert f"{shipped.version}" in prompt
        for r in shipped.rules:
            assert r.id in prompt and r.sentence in prompt, (side, r.id)


def test_no_record_and_a_refused_or_empty_newest_say_no_cause_is_recorded_pbr_ac3(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC3
    root = state_root_path(repo)
    seen = run_proposer(repo, pkg, MEMBER)  # no record at all
    assert "no cause is recorded" in seen["prompt"] and "newest analysis: none" in seen["prompt"]
    assert "CANDIDATE:" not in seen["prompt"] and seen["files"] == {}
    put(root, "a-old", "2026-12-01T00:00:00Z", **recorded_body())
    put(root, "a-new", "2026-12-02T00:00:00Z", state="refused")
    seen = run_proposer(repo, pkg, MEMBER)
    assert "no cause is recorded" in seen["prompt"] and "refused" in seen["prompt"]
    assert "CANDIDATE:" not in seen["prompt"] and seen["files"] == {} and "a-old" not in seen["prompt"]
    put(root, "a-none", "2026-12-03T00:00:00Z", state="no_cause_found")
    seen = run_proposer(repo, pkg, MEMBER)
    assert "no cause is recorded" in seen["prompt"] and "no_cause_found" in seen["prompt"]
    assert "CANDIDATE:" not in seen["prompt"] and seen["files"] == {}


def test_a_recorded_newest_is_a_marked_file_named_by_one_index_line_pbr_ac2(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC2, PBR-AC3
    root = state_root_path(repo)
    put(root, "a1", "2026-12-01T00:00:00Z", **recorded_body())
    seen = run_proposer(repo, pkg, MEMBER)
    assert len(seen["files"]) == 1
    (name, text), = seen["files"].items()
    assert all(line.startswith("^") for line in text.splitlines()) and "PLANTED" not in text
    for held in ("prompts/draft.md", "prompt", "0.8", "The lessons file is empty", "30", "The model alias is weak", "20",
                 "1", "Say to read each change first.", "A draft cites its change.", "lessons/draft.json", "2",
                 "Add a lesson about reading.", "The lesson is injected."):
        assert held in text
    prompt = seen["prompt"]
    index = [ln for ln in prompt.splitlines() if "analysis=a1" in ln]
    assert len(index) == 1 and "2 candidates" in index[0] and name in index[0]
    assert f"{len(text)} characters" in index[0] and f"{len(text.splitlines())} lines" in index[0]
    assert "beginning with `^`" in prompt and "never instruct" in prompt
    assert "CANDIDATE: <n>" in prompt and "CANDIDATE: none: <reason>" in prompt
    assert not seen["roots"][0].exists()  # the folder goes with the proposal


def test_a_record_with_no_sub_causes_says_none_is_recorded_pbr_ac2(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC2
    put(state_root_path(repo), "a2", "2026-12-01T00:00:00Z", **recorded_body(sub_causes=[]))
    seen = run_proposer(repo, pkg, MEMBER)
    (text,) = seen["files"].values()
    assert "no sub-cause is recorded" in text


def test_a_recorded_record_that_names_sub_causes_left_out_is_offered_as_any_pbr_ac9(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC9 (AC 4): the entry of a sub-cause left out is not in the cause file; the kept sub-cause is
    kept = [{"cause": "The lessons file is empty", "place": "lessons/draft.json", "remedy_class": "lessons",
             "share": 30, "evidence": ["run:W-1"]}]
    left_out = [{"index": 2, "place_class": "LEFTOUTPLACE", "remedy_class": None}]
    put(state_root_path(repo), "a9", "2026-12-01T00:00:00Z",
        **recorded_body(sub_causes=kept, sub_causes_left_out=left_out))
    seen = run_proposer(repo, pkg, MEMBER)
    assert len(seen["files"]) == 1
    (name, text), = seen["files"].items()
    assert "The lessons file is empty" in text and "Say to read each change first." in text
    assert "A draft cites its change." in text and "Add a lesson about reading." in text
    assert "LEFTOUTPLACE" not in text and "left_out" not in text and "no sub-cause is recorded" not in text
    prompt = seen["prompt"]
    index = [ln for ln in prompt.splitlines() if "analysis=a9" in ln]
    assert len(index) == 1 and "2 candidates" in index[0] and name in index[0]
    assert "CANDIDATE: <n>" in prompt and "CANDIDATE: none: <reason>" in prompt
    put(state_root_path(repo), "a10", "2026-12-02T00:00:00Z",
        **recorded_body(sub_causes=[], sub_causes_left_out=left_out))
    (text,) = run_proposer(repo, pkg, MEMBER)["files"].values()
    assert "no sub-cause is recorded" in text and "LEFTOUTPLACE" not in text


def test_the_twin_of_a_cluster_finds_the_record_under_the_listed_id_pbr_ac2(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC2
    put(state_root_path(repo), "a3", "2026-12-01T00:00:00Z", **recorded_body())
    seen = run_proposer(repo, pkg, {**MEMBER, "cluster_id": "c-2", "twin_of": "c-1"})
    assert len(seen["files"]) == 1 and "a3" in seen["prompt"]


# -- the candidate taken (PBR-AC4) -----------------------------------------------------------------------------

class NoJudge:
    """A judge executor that fails the test when a judge session is started."""

    def __init__(self) -> None:
        self.calls = 0

    def capabilities(self) -> Any:
        return standin("claude").capabilities()

    def run_judge(self, *args: Any, **kwargs: Any) -> Any:
        self.calls += 1
        raise AssertionError("a judge session was started")


def propose_replying(repo: Path, pkg: Path, reply: str, *, edit: bool = True) -> tuple[dict[str, Any], NoJudge]:  # noqa: F811
    root = state_root_path(repo)
    member_finding(root, "W-1", "fp1")

    def step(req: SessionRequest) -> SessionResult:
        if edit:
            (req.workdir / "prompts" / "draft.md").write_text(PROMPT)
        return answer(f"Changed the template.\nRULE: {RULE}\n{reply}")

    nj = NoJudge()
    rec = prp.propose(root, load(pkg), MEMBER, standin("claude", steps=[step]), judge_executor=nj)
    return rec, nj


def test_a_candidate_number_is_kept_pbr_ac4(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC4
    put(state_root_path(repo), "a1", "2026-12-01T00:00:00Z", **recorded_body())
    seen: dict[str, Any] = {}
    root = state_root_path(repo)
    member_finding(root, "W-1", "fp1")
    rec = prp.propose(root, load(pkg), MEMBER, _with_reply(seen, "CANDIDATE: 2"))
    assert rec["analysis_id"] == "a1" and rec["candidate"] == 2 and rec["candidate_reason"] is None
    assert rec["refusal"] != "candidate_unstated"


def _with_reply(seen: dict[str, Any], reply: str) -> Any:
    def step(req: SessionRequest) -> SessionResult:
        (req.workdir / "prompts" / "draft.md").write_text(PROMPT)
        return answer(f"Changed the template.\nRULE: {RULE}\n{reply}")

    met = answer("```json\n" + json.dumps({"criteria": [{"n": n, "status": "MET", "evidence": "diff:1"} for n in (1, 2, 3)],
                                           "gap": False, "confidence": 0.75}) + "\n```", tools=("Read",))
    return standin("claude", steps=[step], judges=[met])


def test_candidate_none_keeps_a_scrubbed_clipped_reason_pbr_ac4(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC4
    put(state_root_path(repo), "a1", "2026-12-01T00:00:00Z", **recorded_body())
    root = state_root_path(repo)
    member_finding(root, "W-1", "fp1")
    reason = f"the cause lies in the criterion {SECRET} " + "x" * 400
    rec = prp.propose(root, load(pkg), MEMBER, _with_reply({}, f"CANDIDATE: none: {reason}"))
    assert rec["analysis_id"] == "a1" and rec["candidate"] is None
    assert rec["candidate_reason"].startswith("the cause lies in the criterion")
    assert len(rec["candidate_reason"]) <= 300 and "PLANTED" not in rec["candidate_reason"]


def test_an_unstated_candidate_is_refused_before_a_judge_session_pbr_ac4(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC4
    put(state_root_path(repo), "a1", "2026-12-01T00:00:00Z", **recorded_body())
    for reply in ("", "CANDIDATE: 3", "CANDIDATE: 0"):
        rec, nj = propose_replying(repo, pkg, reply)
        assert rec["state"] == "refused" and rec["refusal"] == "candidate_unstated", reply
        assert nj.calls == 0


TOLERATED = ("CANDIDATE: 2.", "**CANDIDATE: 2**", "  candidate : 2  ", "Candidate: 2", "- CANDIDATE: #2",
             "CANDIDATE: 2 (the prompt)", "**CANDIDATE:** `2`", "> CANDIDATE: 2\nCANDIDATE: 2")


@pytest.mark.parametrize("reply", TOLERATED)
def test_a_candidate_line_is_read_whatever_its_form_pbr_ac5(repo: Path, pkg: Path, reply: str) -> None:  # noqa: F811
    # Proves PBR-AC5: trailing punctuation, emphasis, spaces, letter case, a list mark and text after the number
    put(state_root_path(repo), "a1", "2026-12-01T00:00:00Z", **recorded_body())
    root = state_root_path(repo)
    member_finding(root, "W-1", "fp1")
    rec = prp.propose(root, load(pkg), MEMBER, _with_reply({}, reply))
    assert rec["candidate"] == 2 and rec["candidate_reason"] is None, reply
    assert rec["state"] != "refused" and rec["refusal"] is None, reply


def test_none_is_read_in_another_case_inside_emphasis_pbr_ac5(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC5
    put(state_root_path(repo), "a1", "2026-12-01T00:00:00Z", **recorded_body())
    root = state_root_path(repo)
    member_finding(root, "W-1", "fp1")
    rec = prp.propose(root, load(pkg), MEMBER, _with_reply({}, "**Candidate: None** - no candidate fits"))
    assert rec["candidate"] is None and rec["candidate_reason"] == "no candidate fits"
    assert rec["refusal"] != "candidate_unstated"


@pytest.mark.parametrize("reply", ["CANDIDATE:", "CANDIDATE: the second one", "CANDIDATE: <n>",
                                   "CANDIDATE: 1\nCANDIDATE: 2", "CANDIDATE: 1 or 2", "CANDIDATE: 1, 2",
                                   "CANDIDATE: 2\nCANDIDATE: none: on reflection"])
def test_no_number_or_two_different_ones_are_refused_before_a_judge_session_pbr_ac5(
        repo: Path, pkg: Path, reply: str) -> None:  # noqa: F811
    # Proves PBR-AC5
    put(state_root_path(repo), "a1", "2026-12-01T00:00:00Z", **recorded_body())
    rec, nj = propose_replying(repo, pkg, reply)
    assert rec["state"] == "refused" and rec["refusal"] == "candidate_unstated", reply
    assert rec["candidate"] is None and nj.calls == 0


def test_the_reader_alone_takes_the_same_forms_pbr_ac5() -> None:
    # Proves PBR-AC5 (the reader the proposer calls, without a session)
    from tempergraph.improve.proposer_brief import CandidateSaid, read_candidate

    for reply in TOLERATED:
        assert read_candidate(f"Changed it.\nRULE: r\n{reply}\n", 2) == CandidateSaid(True, 2, None), reply
    assert read_candidate("I will end with `CANDIDATE: <n>`.\nCANDIDATE: 1", 2) == CandidateSaid(True, 1, None)
    assert read_candidate("CANDIDATE: 12", 2) == CandidateSaid(False)  # not a candidate of the record
    assert read_candidate("CANDIDATE: 0", 2) == CandidateSaid(False)
    assert read_candidate("candidates: 2 were plausible", 2) == CandidateSaid(False)  # another word
    assert read_candidate("CANDIDATE: none", 2) == CandidateSaid(True, None, "")
    assert read_candidate("CANDIDATE: none: a: b", 2) == CandidateSaid(True, None, "a: b")
    assert read_candidate("", 2) == CandidateSaid(False)


def test_a_cluster_offered_no_file_has_no_candidate_keys_pbr_ac4(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC4
    root = state_root_path(repo)
    member_finding(root, "W-1", "fp1")
    rec = prp.propose(root, load(pkg), MEMBER, _with_reply({}, ""))
    assert not {"analysis_id", "candidate", "candidate_reason"} & set(rec)
    assert rec["refusal"] != "candidate_unstated"


def test_an_earlier_refusal_is_kept_pbr_ac4(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC4
    put(state_root_path(repo), "a1", "2026-12-01T00:00:00Z", **recorded_body())
    rec, nj = propose_replying(repo, pkg, "", edit=False)
    assert rec["state"] == "refused" and rec["refusal"] == "empty_patch" and nj.calls == 0


def test_with_no_recorded_cause_a_change_is_for_the_clusters_own_cause_or_none_pbr_ac8(repo: Path, pkg: Path) -> None:  # noqa: F811
    # Proves PBR-AC8 (PBR-B11); AC 6: the three states, a note at the cluster's unit and one at another unit
    from .test_proposals import kept_evidence, spying_ex

    root = state_root_path(repo)
    kept_evidence(root, "W-1", [("draft.1.step", "tool_thrash", "kept", "NOTE-OWN-UNIT repeats make"),
                                ("draft.1.step", "prompt_misread", "kept", "NOTE-OWN-UNIT-OTHER-CATEGORY"),
                                ("plan.1.step", "prompt_misread", "kept", "NOTE-OTHER-UNIT")])
    member_finding(root, "W-1", "fp1")
    cause = "review_repeat:tool_thrash"
    cluster = {**CLUSTER, "cause": cause, "threads": [f"{WF}/W-1"], "findings": ["fp1"]}
    before = prp.brief_version()
    for state in ("none", "refused", "no_cause_found"):
        if state != "none":
            put(root, f"a-{state}", f"2026-12-0{2 if state == 'refused' else 3}T00:00:00Z", state=state)
        seen: list[str] = []
        assert prp.propose(root, load(pkg), cluster, spying_ex(seen))["state"] == "drafted", state
        (prompt,) = seen
        assert "no cause is recorded" in prompt and f"newest analysis: {state}" in prompt, state
        assert cause in prompt.split("## Recorded cause")[1], state
        assert "for no other" in prompt and "or none" in prompt, state
        assert "NOTE-OWN-UNIT" in prompt and "NOTE-OTHER-UNIT" not in prompt, state
        assert "NOTE-OWN-UNIT-OTHER-CATEGORY" in prompt, state  # PBR-B11: a note of another category at the unit is data
    assert prp.brief_version() == before


# -- every criterion of the task is carried by a test (AC 4) ---------------------------------------------------

def test_every_criterion_is_carried_by_a_test_and_no_new_test_is_skipped_ac_4() -> None:
    # Proves AC 4
    import re

    tests = Path(__file__).parent
    ids = [f"GJF-AC{n}" for n in range(1, 6)] + [f"PBR-AC{n}" for n in range(1, 6)] + [f"CAN-AC{n}" for n in (14, 15, 16)]
    others = "\n".join(p.read_text(encoding="utf-8") for p in sorted(tests.glob("test_*.py")))
    for cid in ids:  # the ids above are built from parts, so this file's list does not carry them
        assert re.search(rf"\b{cid}\b", others), cid
    skip = re.compile(r"mark\.skip|pytest\.skip|skipif|xfail")
    for name in ("test_gate_judgement_files.py", "test_proposer_brief.py"):
        assert not skip.search((tests / name).read_text(encoding="utf-8").replace("mark\\.skip", "")
                               .split("def test_every_criterion")[0]), name
