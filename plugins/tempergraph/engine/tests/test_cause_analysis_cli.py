"""`improve analyse`, `improve show <analysis_id>` and the backlog's `analysis` from the command line (CAN-B1 to CAN-B4,
CAN-B21 to CAN-B24, CAN-AC1, CAN-AC2, CAN-AC11, CAN-AC12). A scripted executor stands in for the model."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest

from tempergraph.catalog import Catalog
from tempergraph.executors.standins import answer, standin
from tempergraph.improve import proposals as prp
from tempergraph.package.loader import load
from tempergraph.store.layout import state_root_path

from .fixtures.packages import minimal_package
from .test_cli import cli

TICK = "`" * 3
WF = "release-notes"
GOOD: dict[str, Any] = {
    "cause": "The prompt never says to stop early.", "place": "prompts/draft.md", "remedy_class": "prompt",
    "evidence": ["finding:fp1", "run:r1", "file:prompts/draft.md:1"],
    "candidates": [{"files": ["prompts/draft.md"], "change": "Add a stop rule.", "test": "Check the stop rule holds."}],
    "confidence": 0.8}


def reply(**over: Any) -> str:
    return f"Prose.\n{TICK}json\n{json.dumps({**GOOD, **over})}\n{TICK}\n"


def ex(*texts: str):  # type: ignore[no-untyped-def]
    return standin("claude", steps=[answer(t, cost=0.01) for t in texts])


@pytest.fixture
def world(repo: Path) -> tuple[Path, Catalog, str]:
    """A repository with a package, three runs whose findings share one cause, and the cluster id they form."""
    pkg = minimal_package(repo / "workflows")
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True, capture_output=True)
    subprocess.run(["git", "commit", "-q", "-m", "package"], cwd=repo, check=True, capture_output=True)
    root = state_root_path(repo)
    for i in (1, 2, 3):
        d = root / "runs" / WF / f"r{i}"
        d.mkdir(parents=True)
        f = {"fingerprint": f"fp{i}", "thread": f"{WF}/r{i}", "class": "fault", "side": "workflow", "workflow": WF,
             "unit": "draft", "cause": "planted_cause", "at": f"2026-01-0{i}T00:00:00Z"}
        (d / "findings.json").write_text(json.dumps({"findings": [f]}), encoding="utf-8")
    spec = load(pkg)
    return repo, Catalog(specs={WF: spec}), str(prp.clusters(root, WF)[0]["cluster_id"])


def state_files(root: Path) -> dict[str, bytes]:
    return {str(p.relative_to(root)): p.read_bytes() for p in sorted(root.rglob("*")) if p.is_file()}


def records(root: Path) -> list[Path]:
    d = root / "improve" / "analyses"
    return sorted(d.glob("*.json")) if d.is_dir() else []


def test_analyse_writes_a_record_can_ac1(world: tuple[Path, Catalog, str], capsys: pytest.CaptureFixture[str]) -> None:
    """CAN-AC1: the verb writes one record, `--json` prints it, else one line names id, state and refusal."""
    repo, catalog, cid = world
    root = state_root_path(repo)
    code, out, err = cli(repo, ex(reply()), "improve", "analyse", WF, cid, "--executor", "claude", catalog=catalog)
    assert code == 0, err
    (one,) = records(root)
    rec = json.loads(one.read_text(encoding="utf-8"))
    assert out.strip() == f"analysis {rec['analysis_id']}: recorded"
    code, doc, err = cli(repo, ex(reply()), "improve", "analyse", WF, cid, "--executor", "claude", "--json",
                         catalog=catalog)
    assert code == 0 and doc["state"] == "recorded" and doc["analysis_id"] != rec["analysis_id"], err
    assert len(records(root)) == 2
    assert json.loads((root / "improve" / "analyses" / f"{doc['analysis_id']}.json").read_text("utf-8")) == doc
    capsys.readouterr()
    cli(repo, None, "improve", "--help", catalog=catalog)
    assert "analyse" in capsys.readouterr().out
    code, line, _ = cli(repo, ex("no block", "still none"), "improve", "analyse", WF, cid, "--executor", "claude",
                        catalog=catalog)
    assert code == 0 and line.strip().endswith(": refused (unparsed)")
    spec_default = catalog.specs[WF].default_executor
    ran = standin(spec_default, steps=[answer(reply(), cost=0.01)])
    code, doc, err = cli(repo, ran, "improve", "analyse", WF, cid, "--json", catalog=catalog)
    assert code == 0 and doc["state"] == "recorded" and ran.calls, err


def test_analyse_refuses_before_a_session_can_ac2(world: tuple[Path, Catalog, str],
                                                   monkeypatch: pytest.MonkeyPatch) -> None:
    """CAN-AC2: an unknown cluster, an unknown executor and a zero cap exit 2 with no session and nothing written."""
    repo, catalog, cid = world
    root = state_root_path(repo)
    before = state_files(root)
    ran = ex(reply())
    code, _, err = cli(repo, ran, "improve", "analyse", WF, "nope", "--executor", "claude", catalog=catalog)
    assert code == 2 and "no cluster 'nope'" in err and "improve backlog" in err
    code, _, err = cli(repo, ran, "improve", "analyse", WF, cid, "--executor", "nosuch", catalog=catalog)
    assert code == 2 and "nosuch" in err
    from tempergraph.settings import config_paths
    from tempergraph.store.layout import home_path

    path = config_paths(root, home_path())[0]
    assert path is not None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, "defaults": {"run.analysis_cap_usd": 0}}), encoding="utf-8")
    before = state_files(root)
    code, _, err = cli(repo, ran, "improve", "analyse", WF, cid, "--executor", "claude", catalog=catalog)
    assert code == 2 and "improve analyse: analysis_cap_usd is 0, so no session starts" in err
    assert not ran.calls and state_files(root) == before
    path.unlink()
    free = ex("no block", "none")
    code, _, err = cli(repo, free, "improve", "analyse", WF, cid, "--executor", "claude", catalog=catalog)
    assert code == 0, err  # a refused record is written and exits 0
    assert free.calls and all(c.request.options.cost_cap_usd is None for c in free.calls)  # no file, no cost cap
    code, _, err = cli(repo, ex(f"{TICK}json\n{{\"no_cause_found\": true}}\n{TICK}"), "improve", "analyse", WF, cid,
                       "--executor", "claude", catalog=catalog)
    assert code == 0, err


def test_analyse_takes_the_cap_a_package_declares_llim_ac1(world: tuple[Path, Catalog, str]) -> None:
    """LLIM-AC1 (LLIM-B2, CAN-B26): `analysis_cap_usd` of the package's `improvement` object bounds `improve analyse`
    as it does in `config show`, a settings file wins over it, and a declared 0 refuses before a session."""
    repo, catalog, cid = world
    root = state_root_path(repo)
    manifest = repo / "workflows" / WF / "tempergraph.json"
    doc = json.loads(manifest.read_text(encoding="utf-8"))

    def declare(cap: Any) -> None:
        manifest.write_text(json.dumps({**doc, "improvement": {"analysis_cap_usd": cap}}), encoding="utf-8")

    declare(0)
    before = state_files(root)
    ran = ex(reply())
    code, _, err = cli(repo, ran, "improve", "analyse", WF, cid, "--executor", "claude", catalog=catalog)
    assert code == 2 and "analysis_cap_usd is 0" in err
    assert not ran.calls and state_files(root) == before
    declare(3)
    capped = ex(reply())
    code, _, err = cli(repo, capped, "improve", "analyse", WF, cid, "--executor", "claude", catalog=catalog)
    assert code == 0, err
    assert capped.calls and all(c.request.options.cost_cap_usd == 3 for c in capped.calls)
    from tempergraph.settings import config_paths
    from tempergraph.store.layout import home_path

    path = config_paths(root, home_path())[0]
    assert path is not None
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, "defaults": {"run.analysis_cap_usd": 5}}), encoding="utf-8")
    filed = ex(reply())
    code, _, err = cli(repo, filed, "improve", "analyse", WF, cid, "--executor", "claude", catalog=catalog)
    assert code == 0, err
    assert filed.calls and all(c.request.options.cost_cap_usd == 5 for c in filed.calls)
    path.unlink()


def test_show_and_backlog_can_ac12(world: tuple[Path, Catalog, str]) -> None:
    """CAN-AC12: `show` prints an analysis, a proposal and a trial still show; the backlog names the newest record."""
    repo, catalog, cid = world
    root = state_root_path(repo)
    code, backlog, _ = cli(repo, None, "improve", "backlog", WF, "--json", catalog=catalog)
    assert code == 0 and backlog["clusters"][0]["analysis"] is None
    keys = set(backlog["clusters"][0]) - {"analysis"}
    code, first, _ = cli(repo, ex(reply()), "improve", "analyse", WF, cid, "--executor", "claude", "--json",
                         catalog=catalog)
    assert code == 0
    before = state_files(root)
    code, shown, err = cli(repo, None, "improve", "show", first["analysis_id"], catalog=catalog)
    assert code == 0 and shown == first, err
    assert state_files(root) == before
    code, second, _ = cli(repo, ex("no block", "none"), "improve", "analyse", WF, cid, "--executor", "claude",
                          "--json", catalog=catalog)
    assert second["state"] == "refused"
    code, backlog, _ = cli(repo, None, "improve", "backlog", WF, "--json", catalog=catalog)
    c = backlog["clusters"][0]
    assert c["analysis"] == {"analysis_id": second["analysis_id"], "state": "refused"}
    assert set(c) - {"analysis"} == keys
    code, _, err = cli(repo, None, "improve", "show", "nothere", catalog=catalog)
    assert code == 2
    pdir = root / "improve" / "proposals"
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "p1.json").write_text(json.dumps({"proposal_id": "p1", "workflow": WF}), encoding="utf-8")
    code, shown, _ = cli(repo, None, "improve", "show", "p1", catalog=catalog)
    assert code == 0 and shown["proposal_id"] == "p1"


def test_no_code_host_call_in_three_settings_can_ac11(world: tuple[Path, Catalog, str],
                                                       monkeypatch: pytest.MonkeyPatch) -> None:
    """CAN-AC11: no code host call with no hold, the hold at `record` and a dry run; the record is the same."""
    from tempergraph.cli import improve as cli_improve
    from tempergraph.settings import config_paths
    from tempergraph.store.layout import home_path

    repo, catalog, cid = world
    root = state_root_path(repo)

    def host() -> Any:
        raise AssertionError("the verb asked for a code host")

    monkeypatch.setattr(cli_improve, "_host", host)
    path = config_paths(root, home_path())[0]
    assert path is not None
    path.parent.mkdir(parents=True, exist_ok=True)
    seen: list[dict[str, Any]] = []

    def run() -> None:
        before = state_files(root)
        code, doc, err = cli(repo, ex(reply()), "improve", "analyse", WF, cid, "--executor", "claude", "--json",
                             catalog=catalog)
        assert code == 0, err
        after = state_files(root)
        for name, data in after.items():
            if before.get(name) != data:
                assert name.startswith("improve/analyses/"), name
        seen.append({k: doc[k] for k in ("state", "refusal", "cause", "place", "remedy_class", "evidence",
                                         "candidates")})

    path.write_text(json.dumps({"schema_version": 1, "defaults": {}}), encoding="utf-8")
    run()
    monkeypatch.setenv("TEMPERGRAPH_AUTONOMY", "record")
    path.write_text(json.dumps({"schema_version": 1, "defaults": {"run.loop_autonomy": "record"}}), encoding="utf-8")
    run()
    monkeypatch.delenv("TEMPERGRAPH_AUTONOMY")
    path.write_text(json.dumps({"schema_version": 1, "defaults": {"run.loop_dry_run": True}}), encoding="utf-8")
    run()
    assert seen[0]["state"] == "recorded" and seen[0] == seen[1] == seen[2]
