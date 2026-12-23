"""A verification that finds nothing changed writes nothing (AVR-B3; AVR-AC5, AVR-AC6)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .test_verify_renews_diagram import _change_shape, _json, _verify, pkg  # noqa: F401

GENERATED = ("stamp.json", "authoring.json", "diagram/model.json", "diagram/workflow.md")


def _held(root: Path) -> dict[str, bytes]:
    return {rel: (root / rel).read_bytes() for rel in GENERATED}


def _mtimes(root: Path) -> dict[str, int]:
    return {rel: (root / rel).stat().st_mtime_ns for rel in GENERATED}


def test_a_second_verification_with_nothing_changed_leaves_every_generated_file_untouched(
        pkg: Path, tmp_path: Path) -> None:  # noqa: F811
    """AVR-AC5: no byte and no modification time of a generated file moves, and the report says unchanged."""
    code, first = _verify(pkg, tmp_path)
    assert code == 0 and first["unchanged"] == []
    held, times = _held(pkg), _mtimes(pkg)
    code, second = _verify(pkg, tmp_path)
    assert code == 0
    assert _held(pkg) == held
    assert _mtimes(pkg) == times
    assert second["unchanged"] == ["stamp.json", "authoring.json"]
    assert "unchanged" in second["rungs"][9]["note"]


def test_the_time_fields_stay_the_time_the_content_was_first_written(pkg: Path, tmp_path: Path) -> None:  # noqa: F811
    """AVR-AC5: `stamped_at` and `verify.at` keep their first value across verifications of the same content."""
    _verify(pkg, tmp_path)
    at = (_json(pkg / "stamp.json")["stamped_at"], _json(pkg / "authoring.json")["verify"]["at"])
    for _ in range(2):
        _verify(pkg, tmp_path)
    assert (_json(pkg / "stamp.json")["stamped_at"], _json(pkg / "authoring.json")["verify"]["at"]) == at


def test_a_content_change_rewrites_the_stamp_with_a_new_time(pkg: Path, tmp_path: Path) -> None:  # noqa: F811
    """AVR-AC6: a shape change moves the digest, so the stamp is rewritten with a new time; the verify record holds the
    same ladder result, so it keeps its bytes and its time."""
    _verify(pkg, tmp_path)
    stamp, authoring_bytes = _json(pkg / "stamp.json"), (pkg / "authoring.json").read_bytes()
    _change_shape(pkg)
    code, doc = _verify(pkg, tmp_path)
    assert code == 0 and doc["unchanged"] == ["authoring.json"]
    new_stamp = _json(pkg / "stamp.json")
    assert new_stamp["shape_digest"] != stamp["shape_digest"]
    assert new_stamp["stamped_at"] != stamp["stamped_at"]
    assert (pkg / "authoring.json").read_bytes() == authoring_bytes


def test_a_change_of_the_ladders_result_alone_renews_the_verify_record(pkg: Path, tmp_path: Path) -> None:  # noqa: F811
    """AVR-AC6: a verify record whose rung results differ is rewritten with a new time, the stamp is kept."""
    _verify(pkg, tmp_path)
    path = pkg / "authoring.json"
    doc: dict[str, Any] = _json(path)
    doc["verify"]["rungs"]["audit"] = "failed"
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    stamp_bytes = (pkg / "stamp.json").read_bytes()
    stale_at = doc["verify"]["at"]
    code, report = _verify(pkg, tmp_path)
    assert code == 0 and report["unchanged"] == ["stamp.json"]
    assert (pkg / "stamp.json").read_bytes() == stamp_bytes
    assert _json(path)["verify"]["rungs"]["audit"] == "passed"
    assert _json(path)["verify"]["at"] != stale_at
