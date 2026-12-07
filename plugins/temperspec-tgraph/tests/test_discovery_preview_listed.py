"""ts-dis-previewed on the real path: a stand-in run of the package with the real discovery check, where the defect
lies in a document that only the hand-off's `## Changed documents` list names. In a preview the state holds no
hand-off yet, so the list is read from `<task id>.handoff.md` beside the triage note; the preview the session calls
with `tempergraph self-check` then gives the failing finding the gate's check gives for the same files."""

from __future__ import annotations

import io
import re
import subprocess
from pathlib import Path
from typing import Any

import pytest
import test_discovery_preview_run as run
from tempergraph.constants import ExitCode
from tempergraph.executors.standins import answer
from tempergraph.run import selfcheck
from tempergraph.store.layout import state_root_path

OLD = "docs/specs/old-rule.spec.md"  # a spec the base commit holds and the session does not change
OLD_TEXT = ("# Old rule\n\n## Purpose\n\nAn old rule that people depend on.\n\n## Behaviours\n\n"
            "### OLD-B1 The old rule holds\n\nWHEN the tool starts THE tool SHALL keep the old rule (GONE-B9).\n\n"
            "- GIVEN a start WHEN the tool starts THEN the old rule holds\n\n## Acceptance criteria\n\n"
            "- OLD-AC1 (OLD-B1): Started, the tool keeps the old rule\n")


class Listed(run.Stand):
    """A discovery session that writes the fixture's documents and a well-formed hand-off whose `## Changed
    documents` list holds one more line, previews, and mends nothing: the gate's first check sees the files the
    preview saw. Its retry session writes the fixture's own hand-off."""

    def __init__(self, repo: Path, line: str) -> None:
        super().__init__(repo, mend=False)
        self.line = line

    def run_step(self, req: Any, sink: Any) -> Any:
        if req.session_key.split(".")[0] != "discovery":
            return super().run_step(req, sink)
        self.sessions.append("discovery")
        work = Path(req.workdir)
        for f in sorted(p for p in run.FIXTURE.rglob("*") if p.is_file() and p.name != "handoff.md"):
            target = work / f.relative_to(run.FIXTURE)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(f.read_bytes())
        good = (run.FIXTURE / "handoff.md").read_text(encoding="utf-8")
        hand = work / run.HAND
        hand.parent.mkdir(parents=True, exist_ok=True)
        if self.sessions.count("discovery") == 1:
            hand.write_text(good.replace("\n## Decisions", f"{self.line}\n\n## Decisions"), encoding="utf-8")
            (ticket,) = set(re.findall(r"tempergraph self-check ([0-9a-f]{32})", req.prompt))
            out = io.StringIO()
            self.previews.append((selfcheck.run(state_root_path(self.repo), ticket, out), out.getvalue()))
        else:
            hand.write_text(good, encoding="utf-8")
        return answer(f"Closed.\nARTIFACT handoff: {run.HAND}", session_id=f"s-discovery-{len(self.sessions)}")


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir()
    for args in (("init", "-q", "-b", "main"), ("config", "user.email", "t@example.invalid"),
                 ("config", "user.name", "Test")):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    (root / "README.md").write_text("scratch\n", encoding="utf-8")
    (root / OLD).parent.mkdir(parents=True)
    (root / OLD).write_text(OLD_TEXT, encoding="utf-8")
    subprocess.run(["git", "add", "-A"], cwd=root, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "init"], cwd=root, check=True, capture_output=True)
    return root


def _failed(text: str, criterion: str, place: str) -> bool:
    rows = [[c.strip() for c in ln.split("|")] for ln in text.splitlines()]
    return any(r[:3] == ["fail", criterion, place] for r in rows)


@pytest.mark.parametrize(("line", "criterion", "place"), [
    ("- `docs/specs/confg-file.spec.md`: new", "ts-dis-form", "docs/specs/confg-file.spec.md"),  # a path with a typo
    (f"- `{OLD}`: read", "ts-dis-links", OLD),  # an unchanged spec that links an id no spec defines
])
def test_ts_dis_previewed_a_defect_only_the_handoffs_list_names_fails_the_preview_as_it_fails_the_gate(
        repo: Path, line: str, criterion: str, place: str) -> None:
    # ts-dis-previewed
    stand = Listed(repo, line)
    out = run._go(repo, stand)
    assert out.exit_code is ExitCode.FINISHED, out.message
    first = run._checks(repo)[0]
    assert first["result"] == "FAIL" and first["failed"] == [criterion], first
    (code, printed), *_ = stand.previews
    assert code == 0 and _failed(printed, criterion, place), printed
