"""One finding for each cited criterion or standard of the kept artifact observations (ALN-AC24)."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from tempergraph.executors.standins import standin
from tempergraph.improve import child, kept_findings
from tempergraph.improve.codehost import MemoryCodeHost
from tempergraph.improve.record import read_findings, write_findings

from .test_artifact_loop_child import CANARY, World, _finding, _wrote, kept_obs, reply

CAUSE = "artifact_observation:output_below_standard"


def test_aln_ac24_two_standard_lines_and_a_criterion_give_a_finding_each(tmp_path: Path) -> None:
    # ALN-AC24 (ALN-B34, ALN-B35)
    w = World(tmp_path, "K-1")
    _wrote(w)
    write_findings(w.root, "demo", "K-1", "demo/K-1", [_finding()])  # a model-free fault of the run on `draft`
    observations = [kept_obs(), kept_obs(), kept_obs(standard={"file": "docs/style.md", "line": 2}),
                    kept_obs(category="criterion_met_goal_unmet", remedy_class="brief", criterion="c-file",
                             standard=None, diff=[{"file": "out/a.txt", "line": 3}])]
    w.run(standin("claude", judges=[reply(*observations)]), MemoryCodeHost())
    mine = [f for f in read_findings(w.root, "demo", "K-1") if f.get("lens") == "artifact"]
    assert all(f["unit"] == "draft" for f in mine)
    standards = [f["standard"] for f in mine if f["cause"] == CAUSE]
    assert len(standards) == len(set(standards)) == 2
    assert all(s.startswith("docs/style.md#") and CANARY not in s and "rule" not in s for s in standards)
    assert [f["criterion"] for f in mine if f["cause"] != CAUSE] == ["c-file"]


def _kept_run(root: Path, task: str, standard_id: str) -> None:
    public: dict[str, Any] = {"category": "output_below_standard", "check": "kept", "units": ["draft"],
                              "criterion": None}
    log = child.loop_log(root, "demo", task)
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(json.dumps({"kind": "artifact_review_done", "observations": [public],
                               "standard_ids": [standard_id]}) + "\n")


def test_aln_ac24_observations_citing_different_standards_corroborate_each_other(tmp_path: Path) -> None:
    # ALN-AC24 (ALN-B35): three runs keep the category on the unit, each citing another line
    for n in range(3):
        _kept_run(tmp_path, f"S-{n}", f"docs/style.md#{n}")
    (line,) = kept_findings.record_artifact(tmp_path, "demo", "S-2", "demo/S-2")
    assert line["corroborated_by"] == "repeat" and line["standard"] == "docs/style.md#2"
    assert kept_findings.record_artifact(tmp_path, "demo", "S-2", "demo/S-2") == []
