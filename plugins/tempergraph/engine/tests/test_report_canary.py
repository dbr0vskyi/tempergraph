"""A canary in any text of a run reaches no report (specs loop-failure-facts LFF-B8, loop-report-fields LRF-AC3,
security SEC-AC11, judge-and-verdict JDG-AC20; task l2 AC 5). Engine fixtures that name no workflow (EWB)."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path
from typing import Any

from tempergraph.improve import filing
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox

from .test_filing import NOW
from .test_loop_report_fields import REPO, _candidate, _finding_for
from .test_report_pairs import D1, LONG, _judgement, _records
from .test_report_requirement_place import CANARY, _both, _cand, _places

TEXTS = {
    "finding": "zq9canaryFINDINGtext",
    "evidence": "zq9canaryCHECKevidence",
    "fix": "zq9canaryFIXtext",
    "reason": "zq9canaryREASONtext",
    "place": "zq9canaryPLACEnotListed.py:7",
}
ALL = [*TEXTS.values(), CANARY]
OTHER = "other/repo"


def _texted(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every record that can hold a text of a run holds a canary in each text field."""
    out = []
    for r in records:
        if r["kind"] == "judgement":
            r = {**r, "findings": TEXTS["finding"], "evidence": TEXTS["evidence"], "fix": TEXTS["fix"],
                 "reason": TEXTS["reason"], "place": TEXTS["place"]}
        elif r["kind"] in ("check", "gate"):
            r = {**r, "evidence": TEXTS["evidence"], "reason": TEXTS["reason"], "fix": TEXTS["fix"]}
        out.append(r)
    return out


def _judge_cand(own: str | None) -> Candidate:
    c = _cand(own, places=_places())
    return dataclasses.replace(c, records=_texted(c.records))


def _everything(tmp_path: Path, cand: Candidate) -> str:
    """The title, labels, body and comment the report gives to the code host, as one text."""
    d = filing.decide(cand, [], REPO, now=NOW)
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]
    (issue,) = host.issues
    return "\n".join([str(issue), *(str(c) for c in host.comments)])


def test_ac5_lff_ac17_a_canary_in_a_text_of_a_run_is_in_no_report_to_another_repository(tmp_path: Path) -> None:  # LFF-AC17, SEC-AC11, AC 5
    shown = _everything(tmp_path, _judge_cand(OTHER))
    for canary in ALL:
        assert canary not in shown, canary


def test_ac5_lrf_ac3_the_texts_are_in_no_report_at_all_and_a_tracked_file_name_only_in_the_own_one(tmp_path: Path) -> None:  # LRF-AC3, SEC-AC11, AC 5
    shown = _everything(tmp_path, _judge_cand(REPO))
    for canary in TEXTS.values():
        assert canary not in shown, canary
    assert CANARY not in shown  # the canary is the judge's place, which is no entry of `places`


def test_ac5_a_check_finding_with_a_canary_in_its_evidence_and_place_reaches_no_report(tmp_path: Path) -> None:  # LFF-AC17, AC 5
    f = _finding_for("check_fail:draft", failed=["c1"], place=TEXTS["place"], evidence=TEXTS["evidence"],
                     fix=TEXTS["fix"], reason=TEXTS["reason"])
    c = dataclasses.replace(_candidate(f), records=_texted(_candidate(f).records), own_repository=OTHER)
    for own in (OTHER, REPO):
        shown = _everything(tmp_path / own.replace("/", "_"), dataclasses.replace(c, own_repository=own))
        for canary in TEXTS.values():
            assert canary not in shown, (own, canary)


def test_ac5_jdg_ac20_a_digest_is_named_for_what_it_digests_is_16_hex_digits_and_shown_from_40_characters(tmp_path: Path) -> None:  # JDG-AC20, LFF-AC17, AC 5
    long = _everything(tmp_path / "long", _pair_cand(LONG))
    assert "finding digest" in long and D1 in long
    assert re.fullmatch(r"[0-9a-f]{16}", D1)
    short = _everything(tmp_path / "short", _pair_cand(39))
    assert "too short" in short and D1 not in short
    edge = _everything(tmp_path / "edge", _pair_cand(40))
    assert D1 in edge


def test_ac5_jdg_ac20_a_path_digest_is_named_path_digest_and_shown_only_from_40_characters(tmp_path: Path) -> None:  # JDG-AC20, AC 5
    long_path = "src/" + "deeply_nested_module_name/" * 2 + "tracked_file.py"
    short = _everything(tmp_path / "s", dataclasses.replace(_judge_cand(OTHER)))
    assert "path digest" in short and "too short" in short and _places()["c1"]["digest"] not in short
    c = _cand(OTHER, places=_places(long_path))
    longer = _everything(tmp_path / "l", dataclasses.replace(c, records=_texted(c.records)))
    assert "path digest" in longer and _places(long_path)["c1"]["digest"] in longer
    assert long_path not in longer


def _pair_cand(chars: int) -> Candidate:
    js = [_judgement(1, visit=1, chars=chars), _judgement(2, visit=1, chars=chars)]
    c = _candidate(_finding_for("judge_blocked:c1", failed=[]), records=_texted(_records(js)))
    declared = {**c.declared, "criteria": [*c.declared.get("criteria", []), "c2"], "outputs": ["report"]}
    return dataclasses.replace(c, declared=declared, own_repository=OTHER)
