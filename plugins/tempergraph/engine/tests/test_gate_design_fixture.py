"""The engine fixture pair of the gate design findings: one workflow that breaks each of the five rules and one that
breaks none, audited, validated, started and resumed (GDR-AC7, GDR-AC8; AC 5 of the task: the catalog stays closed)."""

from __future__ import annotations

import dataclasses
import io
import json
from pathlib import Path
from typing import Any

import pytest

from tempergraph.audit import AuditContext, audit
from tempergraph.audit import catalog as cat
from tempergraph.cli.main import main
from tempergraph.constants import ExitCode
from tempergraph.contracts import ProbeReport, ThreadState, WorkflowSpec
from tempergraph.durability.status import classify
from tempergraph.executors.capabilities import DECLARED
from tempergraph.executors.launcher import ShellTiming
from tempergraph.executors.registry import Registry
from tempergraph.executors.standins import standin
from tempergraph.model.validate import validate
from tempergraph.package.loader import load_package
from tempergraph.run.runner import RunSettings, resume, start
from tempergraph.store.layout import state_root_path

from .fixtures.packages import package_parts, write
from .test_run import DRAFT, REVIEW, judge, registry, verdict_block

RULES = ("check-criterion-no-consumer", "check-criterion-matches-prose", "judge-own-criteria-over-limit",
         "judge-shown-check-criterion", "criterion-about-the-package")
NO_SLEEP = RunSettings(sleep=lambda s: None)
CAPS = {"claude": DECLARED["claude"]}

HEAD = '''
from tempergraph.api import Criterion, Gate, Judge, Routing, Step, Value, Workflow

from .checks import gate_check


def crit(cid, text, **kw):
    return Criterion(id=cid, text=text, check_method="Read the notes", **kw)


def judge():
    return Judge(stance="Verify against the artifacts.", brief="Read the artifacts.", references=["notes"],
                 timeout_s=300, model="medium", effort="medium", sizing="Reads one file against one criterion")


def step(gate, **kw):
    return Step(prompt="Write the notes for {request} into notes.", tools=["read", "write"], gate=gate,
                timeout_s=900, model="medium", effort="medium", sizing="One short document from one request", **kw)
'''

BREAKING = HEAD + '''

def workflow():
    judged = [crit("j0", "Part 0 reads well")] + [crit(f"j{i}", f"Part {i} reads well", severity="warning")
                                                   for i in range(1, 5)]
    judged.append(crit("c-pkg", "The package stays small", severity="warning", about_package=True))
    judged.append(crit("c-prose", "The notes name the version", severity="warning", verified_by="check",
                       check_reads="prose"))
    review = Gate(judge=judge(), criteria=[crit("r1", "The notes read well")])
    return Workflow(order=["draft", "review"], routing=Routing(description="Write notes"),
                    issue_repository="acme/notes", allow_commands=["git status"],
                    units={"draft": step(Gate(check=gate_check, judge=judge(), criteria=judged),
                                         produces={"notes": "file"}),
                           "review": step(review, produces={"verdict": Value(choices=["ok", "redo"])})})
'''

CLEAN = HEAD + '''

def workflow():
    first = Gate(judge=judge(), criteria=[crit("d1", "The notes read well"), crit("d2", "The notes are complete")])
    review = Gate(judge=judge(), criteria=[crit("r1", "The notes read well")])
    return Workflow(order=["draft", "review"], routing=Routing(description="Write notes"),
                    issue_repository="acme/notes", allow_commands=["git status"],
                    units={"draft": step(first, produces={"notes": "file"}),
                           "review": step(review, produces={"verdict": Value(choices=["ok", "redo"])})})
'''

CHECKS = '''
from tempergraph.api import CheckFinding, CheckResult


def gate_check(ctx):
    return CheckResult(result="PASS", evidence="ok", findings=[CheckFinding(status="pass", criterion="%s")])
'''


def package(parent: Path, name: str, source: str, finding: str, ignore: list[dict[str, Any]] | None = None) -> Path:
    mod = name.replace("-", "_")
    root = package_parts(parent / name, name, units=("draft", "review"))
    write(root, ".claude-plugin/plugin.json", {"name": f"{name}-tgraph", "version": "0.1.0"})
    doc: dict[str, Any] = {"schema_version": 1, "name": name, "entry": f"{mod}:workflow", "workflow_api": 1}
    if ignore is not None:
        doc["audit"] = {"ignore": ignore}
    write(root, "tempergraph.json", doc)
    write(root, f"workflow/{mod}/__init__.py", source)
    write(root, f"workflow/{mod}/checks.py", CHECKS % finding)
    return root


def spec_of(root: Path) -> WorkflowSpec:
    return load_package(root).spec


def audit_json(root: Path, tmp: Path, fail_on: str = "warning", all_: bool = True) -> tuple[int, dict[str, Any]]:
    reg = Registry()
    reg.register(standin("claude", probe_report=ProbeReport(ok=True, version="2.1.329")))
    out = io.StringIO()
    argv = ["audit", str(root), "--layer", "definition", "--format", "json", "--fail-on", fail_on]
    code = main(argv + (["--all"] if all_ else []), registry=reg, cwd=tmp, out=out, err=io.StringIO())
    return code, json.loads(out.getvalue())


def ctx(tmp: Path) -> AuditContext:
    return AuditContext(target=tmp, caps=CAPS, probe=lambda name: "2.1.329",
                        timing=lambda budget: ShellTiming(login_s=0.05, plain_s=0.01),
                        which=lambda prog: f"/usr/bin/{prog}", plugin_cache=tmp / "no-cache")


def gdr_of(rep: Any) -> list[Any]:
    return [f for f in rep.findings if f.rule in RULES]


def gdr(doc: dict[str, Any]) -> list[dict[str, Any]]:
    return [f for f in doc["findings"] if f["rule"] in RULES]


@pytest.fixture
def pair(tmp_path: Path) -> tuple[Path, Path]:
    return (package(tmp_path, "gdr-broken", BREAKING, "c-prose"), package(tmp_path, "gdr-clean", CLEAN, "k1"))


def test_gdr_ac7_the_fixture_pair_leaves_one_finding_of_each_rule_and_none(pair: tuple[Path, Path],
                                                                         tmp_path: Path) -> None:  # GDR-AC7
    _, broken = audit_json(pair[0], tmp_path)
    got = {f["rule"]: (f["unit"], f["item"]) for f in gdr(broken)}
    assert len(gdr(broken)) == 5
    assert got == {"check-criterion-no-consumer": ("draft", "c-prose"), "check-criterion-matches-prose": ("draft", "c-prose"),
                   "judge-own-criteria-over-limit": ("draft", None), "judge-shown-check-criterion": ("draft", "c-prose"),
                   "criterion-about-the-package": ("draft", "c-pkg")}
    assert gdr(audit_json(pair[1], tmp_path)[1]) == []


def test_gdr_ac8_the_findings_are_info_exit_zero_and_rank_last(pair: tuple[Path, Path], tmp_path: Path) -> None:  # GDR-AC8
    spec = spec_of(pair[0])
    # the fixture's own unrelated warnings (seeds, readiness, docs drift) are ignored with a reason, so only the
    # five findings stay live and the exit code shows what they alone do
    loud = sorted({f.rule for f in audit(spec, {"definition"}, ctx(tmp_path)).findings if f.severity != "info"})
    held = [{"rule": r, "reason": "Accepted for this workflow."} for r in loud]
    quiet = package(tmp_path / "quiet", "gdr-broken", BREAKING, "c-prose", held)
    for level in ("warning", "error"):
        rep = audit(spec, {"definition"}, ctx(tmp_path))  # the definition layer alone: no package noise
        assert len(gdr_of(rep)) == 5 and {f.severity for f in gdr_of(rep)} == {"info"}
        without = dataclasses.replace(rep, findings=[f for f in rep.findings if f.rule not in RULES])
        assert rep.exit_code(level) == without.exit_code(level)  # the five add nothing to the exit code
        ranks = [f.severity for f in rep.findings]
        assert ranks == sorted(ranks, key={"error": 0, "warning": 1, "info": 2}.__getitem__)
        # through the verb the five findings change no exit code and rank after every error and warning
        code, doc = audit_json(quiet, tmp_path, level)
        assert code == 0, [(f["rule"], f["severity"]) for f in doc["findings"] if not f["ignored"]]
        assert len(gdr(doc)) == 5 and {f["severity"] for f in gdr(doc)} == {"info"}
        sev = [f["severity"] for f in doc["findings"]]
        last_loud = max((i for i, s in enumerate(sev) if s in ("error", "warning")), default=-1)
        assert min(i for i, f in enumerate(doc["findings"]) if f["rule"] in RULES) > last_loud


def test_gdr_ac8_a_package_ignores_each_rule_with_a_reason_and_a_lapsed_until_shows_it(tmp_path: Path) -> None:  # GDR-AC8
    held = [{"rule": r, "reason": "Accepted for this workflow."} for r in RULES]
    root = package(tmp_path, "gdr-broken", BREAKING, "c-prose", held)
    _, doc = audit_json(root, tmp_path, "warning")
    assert len(gdr(doc)) == 5 and all(f["ignored"] and f["ignored"]["reason"] for f in gdr(doc))
    lapsed = [dict(e, until="2020-01-01") for e in held]
    root = package(tmp_path / "again", "gdr-broken", BREAKING, "c-prose", lapsed)
    _, doc = audit_json(root, tmp_path, "warning")
    assert len(gdr(doc)) == 5 and all(f["ignored"] is None for f in gdr(doc))


def test_gdr_ac8_both_workflows_validate_alike_start_resume_and_end_in_one_state(pair: tuple[Path, Path],
                                                                               repo: Path) -> None:  # GDR-AC8
    specs = {n: dataclasses.replace(spec_of(p), outcome=None) for n, p in zip(("broken", "clean"), pair, strict=True)}
    found = {n: sorted((f.code, f.severity) for f in validate(s, CAPS)) for n, s in specs.items()}
    # the five findings add no validation finding: the errors are the same (none), and every finding of the clean
    # one is also the broken one's; the broken one adds only what its check gate and fail-case-less check bring
    assert [x for x in found["broken"] if x[1] == "error"] == [x for x in found["clean"] if x[1] == "error"] == []
    assert set(found["clean"]) <= set(found["broken"])
    assert {c for c, _ in found["broken"]} - {c for c, _ in found["clean"]} <= {
        "check_without_fail_case", "check_without_pass_case", "docs-drift"}
    width = {"broken": 7, "clean": 2}  # the criteria of the first unit's gate
    final = {}
    for name, spec in specs.items():
        ex = standin("claude", steps=[DRAFT], judges=[judge(verdict_block(*["UNVERIFIABLE"] * width[name]))])
        out = start(spec, "T-1", {"request": "x"}, repo, registry(ex), NO_SLEEP)
        assert out.exit_code is ExitCode.PAUSED, out.message
        ex.steps = [DRAFT, REVIEW]
        ex.judges = [judge(verdict_block(*["MET"] * width[name])), judge(verdict_block("MET"))]
        back = resume(spec, "T-1", repo, registry(ex), decision="retry", settings=NO_SLEEP)
        assert back.exit_code is ExitCode.FINISHED, back.message
        final[name] = classify(state_root_path(repo), spec, "T-1")
    assert final == {"broken": ThreadState.FINISHED, "clean": ThreadState.FINISHED}


def test_ac5_the_catalog_stays_closed_a_package_ignores_a_rule_and_adds_none(tmp_path: Path) -> None:  # AC 5
    before = [r.id for r in cat.RULES]
    held = [{"rule": "my-own-stricter-rule", "reason": "A package rule."}]
    root = package(tmp_path, "gdr-broken", BREAKING, "c-prose", held)
    _, doc = audit_json(root, tmp_path, "warning")
    unknown = [f for f in doc["findings"] if f["rule"] == "ignore-rule-unknown"]
    assert len(unknown) == 1 and "my-own-stricter-rule" in json.dumps(unknown[0]) and unknown[0]["severity"] == "info"
    assert [r.id for r in cat.RULES] == before and "my-own-stricter-rule" not in before
    assert {r.id for r in cat.RULES if r.spec == "GDR"} == set(RULES)
    assert all(r.severity == "info" for r in cat.RULES if r.id in RULES)
