"""The requirement shows its declared text and the place its path or `withheld` (spec loop-report-requirement-and-place,
LRRP; task l2 AC 1, AC 2, AC 5). Engine fixture workflows that name no workflow (EWB)."""

from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

from tempergraph.improve import filing, report_gate
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.filing import Candidate, Outbox

from .test_filing import NOW, declared_names
from .test_loop_report_fields import (
    NR,
    REPO,
    _candidate,
    _comment_six,
    _finding_for,
    _issue_six,
    _records,
)

TEXT = "The note names the owner of the change"
PATH = "src/a.py"
LONG_PATH = "src/" + "deeply_nested_module_name/" * 2 + "tracked_file.py"  # 40 characters or more
DIGEST = "0123456789abcdef"
CANARY = "zq9canaryTRACKEDfile"


def _places(path: str = PATH, line: int = 12, chars: int | None = None) -> dict[str, Any]:
    return {"c1": {"path": path, "line": line, "digest": DIGEST, "chars": len(path) if chars is None else chars}}


def _with_places(places: dict[str, Any] | None) -> list[dict[str, Any]]:
    out = []
    for r in _records():
        if r["kind"] == "judgement" and places is not None:
            r = {**r, "places": places, "place": f"{CANARY}.py:99"}  # a text of the run, never a place of `places`
        out.append(r)
    return out


def _cand(own: str | None, *, places: dict[str, Any] | None = None, text: str | None = TEXT,
          declared_texts: bool = True) -> Candidate:
    f = _finding_for("judge_blocked:c1", failed=[])
    c = _candidate(f, records=_with_places(places))
    declared = {**declared_names(f), **({"texts": {"c1": text}} if declared_texts and text else {})}
    return dataclasses.replace(c, declared=declared, own_repository=own)


def _both(tmp_path: Path, cand: Candidate) -> tuple[str, str]:
    d = filing.decide(cand, [], REPO, now=NOW)
    assert d.action == "file"
    host = MemoryCodeHost(clock=lambda: NOW)
    box = Outbox.at(tmp_path)
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["filed"]
    assert [r["op"] for r in filing.file([d], host, box, now=NOW)] == ["commented"]
    return host.issues[0]["body"], host.comments[0]["body"]


def _lines(tmp_path: Path, cand: Candidate) -> tuple[str, str, str, str]:
    issue, comment = _both(tmp_path, cand)
    i, c = _issue_six(issue), _comment_six(comment)
    assert i == c  # a "seen again" comment carries the same lines
    return i[1], i[2], issue, comment


def test_lrrp_ac1_own_repository_shows_each_criterion_id_and_its_declared_text(tmp_path: Path) -> None:  # LRRP-AC1, AC 1
    _, req, issue, comment = _lines(tmp_path, _cand(REPO, places=_places()))
    assert "`c1`" in req and TEXT in req
    assert TEXT in issue and TEXT in comment


def test_lrrp_ac1_the_repository_matches_without_regard_to_case(tmp_path: Path) -> None:  # LRRP-AC1, AC 1
    _, req, *_ = _lines(tmp_path, _cand(REPO.upper(), places=_places()))
    assert TEXT in req


def test_lrrp_ac1_a_criterion_declared_with_no_text_reads_not_recorded(tmp_path: Path) -> None:  # LRRP-AC1, AC 1
    _, req, *_ = _lines(tmp_path, _cand(REPO, places=_places(), declared_texts=False))
    assert "`c1`" in req and NR in req and TEXT not in req


def test_lrrp_ac1_another_repository_shows_withheld_for_the_text(tmp_path: Path) -> None:  # LRRP-AC1, AC 1
    _, req, issue, comment = _lines(tmp_path, _cand("other/repo", places=_places()))
    assert "`c1`" in req and "withheld" in req
    assert TEXT not in issue and TEXT not in comment


def test_lrrp_ac1_an_unknown_own_repository_counts_every_repository_as_another(tmp_path: Path) -> None:  # LRRP-AC1, AC 1
    _, req, issue, comment = _lines(tmp_path, _cand(None, places=_places()))
    assert "withheld" in req and TEXT not in issue + comment and PATH not in issue + comment


def test_lrrp_ac2_own_repository_shows_the_path_and_line_of_the_judgement_places(tmp_path: Path) -> None:  # LRRP-AC2, AC 2
    where, _, issue, comment = _lines(tmp_path, _cand(REPO, places=_places()))
    assert f"`{PATH}`" in where and "12" in where
    assert PATH in issue and PATH in comment
    assert CANARY not in issue + comment  # the judge's own place text is no entry of `places`


def test_lrrp_ac2_another_repository_withholds_the_path_and_shows_line_and_too_short_digest(tmp_path: Path) -> None:  # LRRP-AC2, AC 2
    where, _, issue, comment = _lines(tmp_path, _cand("other/repo", places=_places()))
    assert "withheld" in where and "12" in where and "too short" in where
    assert PATH not in issue + comment and DIGEST not in issue + comment and CANARY not in issue + comment


def test_lrrp_ac2_another_repository_shows_the_path_digest_of_a_path_of_40_characters_or_more(tmp_path: Path) -> None:  # LRRP-AC2, AC 2
    assert len(LONG_PATH) >= 40
    where, _, issue, comment = _lines(tmp_path, _cand("other/repo", places=_places(LONG_PATH)))
    assert "withheld" in where and DIGEST in where and "too short" not in where
    assert LONG_PATH not in issue + comment and "tracked_file" not in issue + comment


def test_lrrp_ac2_a_record_with_no_place_reads_not_recorded_and_still_files(tmp_path: Path) -> None:  # LRRP-AC2, AC 2
    where, *_ = _lines(tmp_path, _cand(REPO, places=None))
    assert NR in where and PATH not in where
    where, *_ = _lines(tmp_path, _cand(REPO, places={}))
    assert NR in where


def test_lrrp_ac2_a_path_of_201_characters_is_in_no_field(tmp_path: Path) -> None:  # LRRP-AC2, AC 2
    long = "d/" * 100 + "f.py"
    assert len(long) > 200
    where, _, issue, comment = _lines(tmp_path, _cand(REPO, places=_places(long)))
    assert long not in issue + comment and NR in where


def test_lrrp_ac3_a_check_finding_place_and_a_judge_place_that_is_no_entry_are_in_no_report(tmp_path: Path) -> None:  # LRRP-AC3, AC 5
    f = _finding_for("check_fail:draft", failed=["c1"], place=f"{CANARY}.py:7")
    c = dataclasses.replace(_candidate(f, records=_with_places(None)), own_repository=REPO,
                            declared=declared_names(f))
    for own in (REPO, "other/repo"):
        issue, comment = _both(tmp_path / own.replace("/", "_"), dataclasses.replace(c, own_repository=own))
        assert CANARY not in issue + comment
    where, *_ = _lines(tmp_path / "again", _cand(REPO, places=None))
    assert CANARY not in where


def test_lrrp_ac3_another_repository_holds_no_canary_of_a_tracked_path_or_a_text(tmp_path: Path) -> None:  # LRRP-AC3, SEC-AC11, AC 5
    places = _places(f"src/{CANARY}.py")
    _, _, issue, comment = _lines(tmp_path, _cand("other/repo", places=places))
    assert CANARY not in issue + comment and TEXT not in issue + comment


def test_lrrp_ac2_a_path_in_a_field_of_a_report_to_another_repository_is_refused() -> None:  # LRRP-AC2, LRG-B2, AC 5
    own = report_gate.Collector(names=frozenset({"c1"}), other_repository=False)
    own.emit("summary", "place_path", PATH, allowed={PATH})
    assert report_gate.check(own) is None
    other = report_gate.Collector(names=frozenset({"c1"}), other_repository=True)
    other.emit("summary", "place_path", PATH, allowed={PATH})
    assert report_gate.check(other) == ("refused_value", "place_path", "summary")


def test_lrrp_ac3_an_outbox_entry_is_delivered_as_built_for_the_repository_it_was_built_for(tmp_path: Path) -> None:  # LRRP-AC3, AC 5
    sent = {}
    for name, own in (("own", REPO), ("other", "other/repo")):
        host = MemoryCodeHost(clock=lambda: NOW)
        d = filing.decide(_cand(own, places=_places()), [], REPO, now=NOW)
        assert d.repo == REPO
        assert [r["op"] for r in filing.file([d], host, Outbox.at(tmp_path / name), now=NOW)] == ["filed"]
        (issue,) = host.issues
        sent[name] = (issue["repo"], issue["body"])
    assert sent["own"][0] == sent["other"][0] == REPO  # one repository, two bodies, each built for its destination
    assert TEXT in sent["own"][1] and PATH in sent["own"][1]
    assert TEXT not in sent["other"][1] and PATH not in sent["other"][1]


def test_lrrp_ac1_a_declared_text_with_markup_characters_shows_on_one_line_without_them(tmp_path: Path) -> None:  # LRRP-AC1, AC 1
    hostile = "Names the owner\n\n## Injected heading\n[a link](https://x.invalid) `code` <b>bold</b>"
    _, req, issue, comment = _lines(tmp_path, _cand(REPO, places=_places(), text=hostile))
    assert "\n" not in req and "Names the owner ## Injected heading" in req
    for body in (issue, comment):
        assert "\n## Injected" not in body
        assert "[a link]" not in body and "<b>" not in body and "`code`" not in body
