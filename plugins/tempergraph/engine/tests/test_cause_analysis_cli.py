"""`improve analyse`, `improve show <analysis_id>` and the backlog's `analysis` from the command line (CAN-B1 to CAN-B4,
CAN-B21 to CAN-B24, CAN-AC1, CAN-AC2, CAN-AC11, CAN-AC12). A scripted executor stands in for the model."""

from __future__ import annotations

import json
import re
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
    assert c["analysis"] == {"analysis_id": second["analysis_id"], "state": "refused", "refusal": "unparsed",
                             "reason": "no_block"}
    assert set(c) - {"analysis"} == keys
    code, text, _ = cli(repo, None, "improve", "backlog", WF, catalog=catalog)
    line = next(ln for ln in text.splitlines() if ln.startswith(cid))
    assert "refused" in line and "unparsed" in line and "no_block" in line
    code, _, err = cli(repo, None, "improve", "show", "nothere", catalog=catalog)
    assert code == 2
    pdir = root / "improve" / "proposals"
    pdir.mkdir(parents=True, exist_ok=True)
    (pdir / "p1.json").write_text(json.dumps({"proposal_id": "p1", "workflow": WF}), encoding="utf-8")
    code, shown, _ = cli(repo, None, "improve", "show", "p1", catalog=catalog)
    assert code == 0 and shown["proposal_id"] == "p1"


HOST = ({"CLAUDE_CODE_CHILD_SESSION": "1"}, False)  # the host marker of PRV-B12, no terminal
TERMINAL = ({}, True)
CI = ({"CI": "true"}, False)
ENGINE_SESSION = ({"TEMPERGRAPH_SESSION_KEY": "k"}, True)


def test_author_is_read_from_the_caller_cad_ac4(world: tuple[Path, Catalog, str]) -> None:
    """CAD-AC4 (AC 7): a host marker or `--as-agent` writes `agent`, a terminal and a CI job write `person`, the rest of
    the record is the same; a refused declaration or an engine session exits 2, starts no session, writes nothing."""
    repo, catalog, cid = world
    root = state_root_path(repo)
    base = ("improve", "analyse", WF, cid, "--executor", "claude", "--json")
    docs = {}
    for name, sig, extra in (("agent", HOST, ()), ("person", TERMINAL, ()), ("ci", CI, ()),
                             ("flag", TERMINAL, ("--as-agent",))):
        code, docs[name], err = cli(repo, ex(reply()), *base, *extra, catalog=catalog, signals=sig)
        assert code == 0, err
    assert [docs[k]["author"] for k in ("agent", "person", "ci", "flag")] == ["agent", "person", "person", "agent"]
    volatile = {"analysis_id", "at", "author"}
    assert {k: v for k, v in docs["agent"].items() if k not in volatile} == {
        k: v for k, v in docs["person"].items() if k not in volatile}
    for sig, extra, word in ((HOST, ("--caller", "person"), "caller_conflict"),
                             (TERMINAL, ("--caller", "scheduler"), "caller_reserved"),
                             (ENGINE_SESSION, (), "engine_session_caller")):
        before = state_files(root)
        ran = ex(reply())
        code, _, err = cli(repo, ran, *base, *extra, catalog=catalog, signals=sig)
        assert code == 2 and word in err, err
        assert not ran.calls and state_files(root) == before


def test_a_relayed_call_is_recorded_under_the_callers_author_cad_ac4(world: tuple[Path, Catalog, str]) -> None:
    """CAD-AC4 (CAD-B7), AC 7: `--relayed` does not refuse `improve analyse` and changes no author: a host marker
    writes `agent`, a terminal writes `person`, the same as the call without it, and a relay claims no more."""
    repo, catalog, cid = world
    base = ("improve", "analyse", WF, cid, "--executor", "claude", "--json")
    docs = {}
    for name, sig, extra in (("agent", HOST, ()), ("relayed_agent", HOST, ("--relayed",)),
                             ("person", TERMINAL, ()), ("relayed_person", TERMINAL, ("--relayed",))):
        ran = ex(reply())
        code, docs[name], err = cli(repo, ran, *base, *extra, catalog=catalog, signals=sig)
        assert code == 0 and ran.calls and docs[name]["state"] == "recorded", err
    assert [docs[k]["author"] for k in ("agent", "relayed_agent", "person", "relayed_person")] == [
        "agent", "agent", "person", "person"]
    volatile = {"analysis_id", "at"}
    assert ({k: v for k, v in docs["relayed_agent"].items() if k not in volatile}
            == {k: v for k, v in docs["agent"].items() if k not in volatile})
    assert ({k: v for k, v in docs["relayed_person"].items() if k not in volatile}
            == {k: v for k, v in docs["person"].items() if k not in volatile})


def _plant(root: Path, aid: str, cluster: str, state: str, refusal: str | None = None, **extra: Any) -> None:
    from tempergraph.improve import analysis

    rec = analysis.base_record(analysis_id=aid, workflow=WF, cluster_id=cluster, base_version="1", author="person",
                               state=state, refusal=refusal, spend={"sessions": 1}, **extra)
    analysis.write_record(root, rec)


def test_analyses_counts_by_cause_kind_cad_ac5(repo: Path) -> None:
    """CAD-AC5 (AC 3): per cause kind, the recorded and `unparsed` per reason counts, `none` for no reason,
    `unlisted` for an unowned cluster, a twin counted as listed; an empty workflow, an unknown one, `--help`."""
    from tempergraph.improve import analysis_counts

    pkg = minimal_package(repo / "workflows")
    catalog = Catalog(specs={WF: load(pkg)})
    root = state_root_path(repo)
    for i in (1, 2, 3):
        d = root / "runs" / WF / f"r{i}"
        d.mkdir(parents=True)
        fs = [{"fingerprint": f"fp{i}{cause}", "thread": f"{WF}/r{i}", "class": "fault", "side": "workflow",
               "workflow": WF, "unit": f"u{cause}", "cause": cause, "at": f"2026-01-0{i}T00:00:00Z"}
              for cause in ("a:1", "a:2", "b")]
        (d / "findings.json").write_text(json.dumps({"findings": fs}), encoding="utf-8")
    ids = {c["cause"]: c["cluster_id"] for c in prp.clusters(root, WF)}
    assert set(ids) == {"a:1", "a:2", "b"}
    code, empty, err = cli(repo, None, "improve", "analyses", WF, "--json", catalog=catalog)
    assert code == 0 and empty["kinds"] == [], err
    _plant(root, "r1", ids["a:1"], "recorded")
    left = [{"index": 2, "place_class": "path", "remedy_class": None}]
    _plant(root, "r2", ids["a:2"], "recorded", sub_causes_left_out=left)
    _plant(root, "r3", ids["a:1"], "refused", "unparsed", reason="pair", reason_field="remedy_class",
           sub_causes_left_out=left)
    _plant(root, "r4", ids["a:2"], "refused", "unparsed", reason="no_block")
    _plant(root, "r5", ids["a:1"], "refused", "unparsed")  # written before the reasons
    _plant(root, "r6", ids["a:1"], "refused", "session_failed")
    _plant(root, "r7", ids["b"], "recorded")
    _plant(root, "r8", "ghost", "refused", "unparsed", reason="keys")
    before = state_files(root)
    ran = ex(reply())
    code, doc, err = cli(repo, ran, "improve", "analyses", WF, "--json", catalog=catalog)
    assert code == 0, err
    assert not ran.calls and state_files(root) == before
    zero = {r: 0 for r in ("no_reply_text", "no_block", "not_json", "keys", "field_type", "pair", "none")}
    assert doc["kinds"] == [
        {"kind": "a", "analyses": 6, "recorded": 2, "left_out": 1,
         "unparsed": {**zero, "pair": 1, "no_block": 1, "none": 1}},
        {"kind": "b", "analyses": 1, "recorded": 1, "left_out": 0, "unparsed": zero},
        {"kind": "unlisted", "analyses": 1, "recorded": 0, "left_out": 0, "unparsed": {**zero, "keys": 1}}]
    code, text, err = cli(repo, None, "improve", "analyses", WF, catalog=catalog)
    assert code == 0 and "a: 6 analyses, 2 recorded, 1 with a sub-cause left out, unparsed" in text, err
    assert "b: 1 analyses, 1 recorded, unparsed 0" in text, err
    code, _, err = cli(repo, None, "improve", "analyses", "nosuch", catalog=catalog)
    assert code == 2
    listed = [{"cluster_id": "x", "cause": "t:9", "twin_of": "y"}]  # a twin counts as listed
    got = analysis_counts.rows([{"cluster_id": "y", "state": "recorded"}], listed)
    assert [(r["kind"], r["recorded"]) for r in got] == [("t", 1)]
    code, _, _ = cli(repo, None, "improve", "--help", catalog=catalog)
    assert code == 0


def test_improve_help_names_analyses_cad_ac5(world: tuple[Path, Catalog, str], capsys: pytest.CaptureFixture[str]) -> None:
    """CAD-AC5 (CAD-B11): `improve --help` lists `analyses`."""
    repo, catalog, _ = world
    capsys.readouterr()
    cli(repo, None, "improve", "--help", catalog=catalog)
    out = capsys.readouterr().out
    # the action's own entry in the list of actions: the word at the start of a line, then its help text; the help of
    # `analyse` names `improve/analyses/` only inside a path and so does not match
    assert re.search(r"^\s+analyses\s+\S", out, re.M), out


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
