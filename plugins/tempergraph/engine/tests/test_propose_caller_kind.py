"""`improve propose --patch` gives the person's path only to a caller classified `person` (PCI-B7, PCI-B8)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from tempergraph.improve import proposals as prp
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .fixtures.packages import minimal_package
from .test_proposals import PROMPT, RULE, git, outcome_with, patch

NAME = "caller-kind"

CHILD = """
import sys
from pathlib import Path
from tempergraph.catalog import Catalog
from tempergraph.cli.main import main
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.package.loader import load

mode, pkg, repo, *argv = sys.argv[1:]
spec = load(Path(pkg))
reg = Registry()
reg.register(standin("claude"))
signals = ({}, True) if mode == "terminal" else None
sys.exit(main(argv, catalog=Catalog(specs={spec.name: spec}), registry=reg, cwd=Path(repo), signals=signals))
"""


@pytest.fixture
def pkg(repo: Path) -> Path:
    root = minimal_package(repo / "workflows", name=NAME)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "package")
    return root


def cluster_id(repo: Path) -> str:
    root = state_root_path(repo)
    d = root / "runs" / NAME / "T-1"
    d.mkdir(parents=True, exist_ok=True)
    f = {"kind": "finding", "thread": f"{NAME}/T-1", "workflow": NAME, "unit": "draft", "cause": "retries_spent",
         "class": "fault", "side": "workflow", "fingerprint": "workflow-retries_spent",
         "at": "2026-11-19T00:00:00+00:00", "request_digest": "T-1", "machine": "m1"}
    (d / "findings.json").write_text(json.dumps({"findings": [f]}))
    return str(prp.clusters(root, NAME)[0]["cluster_id"])


def both_edits(pkg: Path) -> dict[str, str | None]:
    doc = json.loads((pkg / "evals/cases.json").read_text())
    doc["relabelled"] = True
    return {"prompts/draft.md": PROMPT, "evals/cases.json": json.dumps(doc, indent=2) + "\n"}


def run(mode: str, pkg: Path, repo: Path, home: Path, *argv: str, marker: bool = False) -> Any:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLAUDE", "TEMPERGRAPH"))}
    env["TEMPERGRAPH_HOME"] = str(home)
    if marker:
        env.update(CLAUDE_CODE_CHILD_SESSION="1", CLAUDE_CODE_SESSION_ID="sess-1")
    engine = Path(__file__).resolve().parents[1]
    return subprocess.run([sys.executable, "-c", CHILD, mode, str(pkg), str(repo), *argv],
                          cwd=engine, env=env, capture_output=True, text=True, check=False)


def propose(mode: str, pkg: Path, repo: Path, tmp_path: Path, edits: dict[str, str | None], *extra: str,
            marker: bool = False) -> tuple[int, dict[str, Any] | None, str]:
    diff = tmp_path / "change.diff"
    diff.write_text(patch(pkg, edits))
    cid = cluster_id(repo)
    p = run(mode, pkg, repo, tmp_path / "home", "improve", "propose", NAME, cid, "--patch", str(diff),
            "--rule", RULE, "--json", *extra, marker=marker)
    try:
        doc = json.loads(p.stdout)
    except ValueError:
        doc = None
    return p.returncode, doc, p.stdout + p.stderr


def written(repo: Path) -> list[Path]:
    d = prp.proposals_dir(state_root_path(repo))
    return sorted(d.glob("*.json")) if d.is_dir() else []


@pytest.mark.parametrize(("mode", "extra", "marker"), [
    ("captured", (), True),                  # (a) the host marker
    ("terminal", ("--as-agent",), False),    # (b) a declared agent on a terminal
    ("captured", (), False),                 # (c) no terminal, no marker
    ("captured", ("--relayed",), False),     # (f) --relayed is no way to the person's path
    ("captured", ("--relayed",), True),
])
def test_a_patch_of_a_caller_that_is_no_person_meets_the_proposers_rules(  # PCI-AC7, PCI-AC8
        repo: Path, pkg: Path, tmp_path: Path, mode: str, extra: tuple[str, ...], marker: bool) -> None:
    before = (pkg / "evals/cases.json").read_text()
    code, doc, text = propose(mode, pkg, repo, tmp_path, both_edits(pkg), *extra, marker=marker)
    assert code == 2 and doc is not None, text
    assert doc["state"] == "refused" and doc["refusal"] == "evals_touched" and doc["author"] == "proposer", doc
    assert (pkg / "evals/cases.json").read_text() == before
    # a weakening patch is refused as for a proposer, one that breaks no rule is drafted under `proposer`
    code, doc, text = propose(mode, pkg, repo, tmp_path, {"outcome.json": outcome_with(pkg, severity="warning")},
                              *extra, marker=marker)
    assert code == 2 and doc is not None and doc["refusal"] == "weakening", text
    code, doc, text = propose(mode, pkg, repo, tmp_path, {"prompts/draft.md": PROMPT}, *extra, marker=marker)
    assert code == 0 and doc is not None and doc["state"] == "drafted" and doc["author"] == "proposer", text


def test_a_person_on_a_terminal_keeps_the_persons_path(  # PCI-AC7
        repo: Path, pkg: Path, tmp_path: Path) -> None:
    code, doc, text = propose("terminal", pkg, repo, tmp_path, both_edits(pkg))
    assert code == 0 and doc is not None and doc["state"] == "drafted" and doc["author"] == "person", text
    code, doc, text = propose("terminal", pkg, repo, tmp_path, {"outcome.json": outcome_with(pkg, severity="warning")})
    assert code == 0 and doc is not None and doc["state"] == "drafted", text


def test_a_conflicting_or_reserved_caller_writes_no_proposal(  # PCI-AC9
        repo: Path, pkg: Path, tmp_path: Path) -> None:
    for extra, marker, code_word in ((("--caller", "person"), True, "caller_conflict"),
                                     (("--caller", "scheduler"), False, "caller_reserved")):
        code, _doc, text = propose("captured", pkg, repo, tmp_path, {"prompts/draft.md": PROMPT}, *extra,
                                   marker=marker)
        assert code == 2 and code_word in text, text
        assert written(repo) == []


def test_a_call_without_patch_is_not_classified(repo: Path, pkg: Path, tmp_path: Path) -> None:  # PCI-AC9
    cid = cluster_id(repo)
    p = run("captured", pkg, repo, tmp_path / "home", "improve", "propose", NAME, cid, "--caller", "person",
            marker=True)
    assert "caller_conflict" not in p.stdout + p.stderr
