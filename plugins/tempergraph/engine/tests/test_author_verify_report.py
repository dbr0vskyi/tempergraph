"""A skipped rung of `author verify` names the rung that stopped the ladder (AVR-AC1 to AVR-AC4; task t1 AC 3)."""

from __future__ import annotations

import io
import json
import re
from pathlib import Path
from typing import Any

import pytest

from tempergraph.author import verify as verifymod
from tempergraph.author.scaffold import read_session, scaffold
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin

from .test_scaffold import outcome, session
from .test_verify_renews_diagram import MODULE, NAME, _two_units, _verify  # noqa: F401


@pytest.fixture
def pkg(tmp_path: Path) -> Path:
    o = outcome()
    scaffold(read_session(session(tmp_path, o=o, bp=_two_units(o))), tmp_path / "out" / NAME)
    return tmp_path / "out" / NAME


def _reverse_blueprint_units(pkg: Path) -> None:
    """Only the blueprint changes, so the comparison of rung 2 is the one that fails."""
    path = pkg / "blueprint.json"
    bp = json.loads(path.read_text())
    bp["units"].reverse()
    path.write_text(json.dumps(bp, indent=2))


def _once(codes: list[str]) -> list[str]:
    return list(dict.fromkeys(codes))


def test_avr_ac1_every_rung_after_the_failed_one_names_it_in_json(pkg: Path, tmp_path: Path) -> None:
    """AVR-AC1 (AC 3): the ladder stops at rung 2; rungs 3 to 10 hold the object, rungs 1 and 2 hold none."""
    _reverse_blueprint_units(pkg)
    code, doc = _verify(pkg, tmp_path)
    assert code == 2
    rungs = doc["rungs"]
    assert [r["name"] for r in rungs if r["state"] == "failed"] == ["compare"]
    failed = rungs[1]
    codes = _once([f["code"] for f in failed["findings"]])
    assert "blueprint-difference" in codes
    assert [r["stopped_by"] for r in rungs[:2]] == [None, None]
    for r in rungs[2:]:
        assert r["stopped_by"] == {"rung": 2, "name": "compare", "codes": codes}, r["name"]


def test_avr_ac2_the_codes_are_listed_once_each_in_the_order_of_the_findings(
        pkg: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """AVR-AC2 (AC 3): findings coded a, b, a at rung 3 give the codes a, b on each later rung."""
    def literals(spec: Any, rung: verifymod.Rung) -> None:
        for c in ("a", "b", "a"):
            rung.findings.append(verifymod._row(c, None, f"finding {c}"))

    monkeypatch.setattr(verifymod, "_literals", literals)
    code, doc = _verify(pkg, tmp_path)
    assert code == 2
    rungs = doc["rungs"]
    assert [r["name"] for r in rungs if r["state"] == "failed"] == ["literals"]
    for r in rungs[3:]:
        assert r["stopped_by"] == {"rung": 3, "name": "literals", "codes": ["a", "b"]}, r["name"]
    assert [r["stopped_by"] for r in rungs[:3]] == [None, None, None]


def test_avr_ac3_a_passing_ladder_holds_no_object(pkg: Path, tmp_path: Path) -> None:
    """AVR-AC3 (AC 3): rungs 8 and 9 are skipped (not asked) and no row holds `stopped_by`."""
    code, doc = _verify(pkg, tmp_path)
    assert code == 0, json.dumps([r for r in doc["rungs"] if r["state"] != "passed"], indent=1)
    rungs = doc["rungs"]
    assert [rungs[7]["state"], rungs[8]["state"]] == ["skipped", "skipped"]
    assert all("stopped_by" in r and r["stopped_by"] is None for r in rungs)


def test_avr_ac4_the_text_line_of_every_later_rung_names_the_failed_rung(pkg: Path, tmp_path: Path) -> None:
    """AVR-AC4 (AC 3): without `--json`, rungs 3 to 10 name rung 2, `compare` and the code; rungs 1 and 2 do not."""
    _reverse_blueprint_units(pkg)
    reg = Registry()
    reg.register(standin("claude"))
    out = io.StringIO()
    code = main(["author", "verify", str(pkg)], registry=reg, cwd=tmp_path, out=out, err=io.StringIO())
    assert code == 2
    lines: dict[int, str] = {}
    for line in out.getvalue().splitlines():
        m = re.match(r"^\s?(\d{1,2}) [a-z_]+ ", line)
        if m:
            lines[int(m.group(1))] = line
    assert sorted(lines) == list(range(1, 11))
    for n in (1, 2):
        assert "stopped by" not in lines[n], lines[n]
    for n in range(3, 11):
        assert "stopped by" in lines[n] and "rung 2" in lines[n] and "compare" in lines[n], lines[n]
        assert "blueprint-difference" in lines[n], lines[n]
