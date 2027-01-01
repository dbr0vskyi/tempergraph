"""Issue 564: a first run in a repository with no specs reads and specifies only the component folders the request
names and lists the others in the overview with no spec yet (ts-set-scope), every component when it names none
(ts-set-fallback), and a later run that names a listed folder specifies that folder only (ts-set-later); the setup check
and the capability list read the `no spec yet` line as no missing spec (ts-set-listed, CAPL-AC6)."""

from __future__ import annotations

import dataclasses
import importlib
import json
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import test_parallel_reading as pr
from tempergraph.constants import ExitCode
from tempergraph.contracts import CallableRef
from tempergraph.executors.registry import Registry
from tempergraph.run.checks import CheckContext, GitFacts, run_check
from tempergraph.run.runner import RunSettings, start

ROOT = Path(__file__).resolve().parents[1]
SPEC = pr.SPEC
routing = importlib.import_module("tgwf_temperspec.routing")
TASK = pr.TASK
THREE = {"api/handlers.py": "def get():\n    return 1\n", "web/page.js": "export const p = 1\n",
         "worker/jobs.py": "def run():\n    return 2\n", "docs/guide.md": "# Guide\n"}
REQUEST = "A request to `api/handlers.py` with no id answers 400."
OVERVIEW = ("# Overview\n\n## Purpose\n\nA small service: `docs/specs/api.spec.md` holds its API.\n\n"
            "- web (`web/`): no spec yet\n- worker (`worker/`): no spec yet\n\n## Behaviours\n\n"
            "### OVR-B1 One process\n\nWHEN the service starts THE service SHALL run one process.\n\n"
            "- GIVEN a start WHEN it runs THEN one process runs\n\n## Acceptance criteria\n\n"
            "- OVR-AC1 (OVR-B1): One process runs after a start\n")
API = ("# API\n\n## Purpose\n\nThe API answers requests.\n\n## Behaviours\n\n### API-B1 A request with no id\n\n"
       "WHEN a request has no id THE API SHALL answer 400.\n\n- GIVEN a request with no id WHEN it arrives THEN the "
       "answer is 400\n\n## Acceptance criteria\n\n- API-AC1 (API-B1): A request with no id is answered 400\n")
NOTE = "# Setup: {task}\n\n## Components\n\n- api: `docs/specs/api.spec.md`\n\n## Not covered\n\n{reason}\n"


def _repo(root: Path, files: dict[str, str]) -> Path:
    for name, body in files.items():
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text(body, encoding="utf-8")
    return root


def _listed(root: Path, request: str) -> tuple[dict[str, str], list[str], dict[str, Any]]:
    got = routing.list_components(SimpleNamespace(workdir=root, unit="list_components",
                                                  request={"task_id": TASK, "inputs": {"request": request}}))
    items = json.loads((root / routing.COMPONENT_LIST).read_text(encoding="utf-8"))
    scope = json.loads((root / routing.COMPONENT_SCOPE).read_text(encoding="utf-8"))
    return got, [i["text"] for i in items], scope


def _setup(root: Path, *, changed: tuple[str, ...] = ()) -> dict[str, list[str]]:
    ctx = CheckContext(unit="setup", workdir=root, request={"task_id": TASK},
                       artifacts={"setup": {"overview": "docs/specs/overview.spec.md",
                                            "setup_note": f"docs/tasks/{TASK}.setup.md"}},
                       git=GitFacts(changed_paths=changed), allow=SPEC.allow_commands,
                       out_dir=root.parent / f"{root.name}.out", deadline_at=time.monotonic() + 60)
    res, _ = run_check(SPEC.units["setup"].gate, ctx)
    out: dict[str, list[str]] = {}
    for f in res.findings:
        out.setdefault(str(f.criterion), []).append(f.status)
    return out


def _form_fails(root: Path) -> list[str]:
    ctx = CheckContext(unit="setup", workdir=root, request={"task_id": TASK},
                       artifacts={"setup": {"overview": "docs/specs/overview.spec.md",
                                            "setup_note": f"docs/tasks/{TASK}.setup.md"}},
                       git=GitFacts(), allow=SPEC.allow_commands, out_dir=root.parent / f"{root.name}.form",
                       deadline_at=time.monotonic() + 60)
    res, _ = run_check(SPEC.units["setup"].gate, ctx)
    return [f.place for f in res.findings if f.criterion == "ts-set-form" and f.status == "fail"]


def _written(root: Path, overview: str = OVERVIEW, reason: str = "- None") -> None:
    _repo(root, {"docs/specs/overview.spec.md": overview, "docs/specs/api.spec.md": API,
                 f"docs/tasks/{TASK}.setup.md": NOTE.format(task=TASK, reason=reason)})


def test_ts_set_scope_a_request_in_one_of_three_components_reads_it_alone_and_lists_the_others(tmp_path: Path) -> None:
    root = _repo(tmp_path, THREE)
    got, items, scope = _listed(root, REQUEST)
    assert items == ["api"]
    assert (scope["mode"], scope["unspecified"]) == ("some", ["web", "worker"])
    assert "`api/`" in got["component_scope"] and "`web/`, `worker/`" in got["component_scope"]
    _written(root)
    found = _setup(root)
    assert found["ts-set-scope"] == ["pass"] and found["ts-set-listed"] == ["pass"], found
    assert not [p for p in _form_fails(root) if p.startswith("docs/specs/")]  # no spec form failure for the lines


def test_ts_set_scope_an_overview_that_leaves_out_a_folder_fails(tmp_path: Path) -> None:
    root = _repo(tmp_path, THREE)
    _listed(root, REQUEST)
    _written(root, OVERVIEW.replace("- worker (`worker/`): no spec yet\n", ""))
    assert _setup(root)["ts-set-scope"] == ["fail"]


def test_ts_set_fallback_a_request_that_names_no_folder_reads_every_component_and_the_note_says_why(
        tmp_path: Path) -> None:
    root = _repo(tmp_path, THREE)
    got, items, scope = _listed(root, "Answer 400 to a request with no id.")
    assert items == ["api", "web", "worker"] and scope["mode"] == "all"
    assert routing.NAMES_NONE in got["component_scope"]
    _written(root, OVERVIEW.replace("- web (`web/`): no spec yet\n- worker (`worker/`): no spec yet\n", ""),
             reason=f"- {routing.NAMES_NONE}, so every component is specified")
    assert _setup(root)["ts-set-fallback"] == ["pass"]
    _written(root, reason="- None")
    assert _setup(root)["ts-set-fallback"] == ["fail"]


ALL_OVERVIEW = OVERVIEW.replace("- web (`web/`): no spec yet\n- worker (`worker/`): no spec yet\n", "")
NOTE_SECTIONS = ("# Setup: {task}\n\n## Components\n\n- api: `docs/specs/api.spec.md`\n\n## Anomalies\n\n{anomalies}\n\n"
                 "## Not covered\n\n{reason}\n")


def _fallback(root: Path, anomalies: str = "- None", reason: str = "- None") -> tuple[str, str]:
    """The ts-set-fallback status and fix of a note with the given Anomalies and Not covered, for a request that
    names no folder."""
    _repo(root, THREE)
    _listed(root, "Answer 400 to a request with no id.")
    _repo(root, {"docs/specs/overview.spec.md": ALL_OVERVIEW, "docs/specs/api.spec.md": API,
                 f"docs/tasks/{TASK}.setup.md": NOTE_SECTIONS.format(task=TASK, anomalies=anomalies, reason=reason)})
    ctx = CheckContext(unit="setup", workdir=root, request={"task_id": TASK},
                       artifacts={"setup": {"overview": "docs/specs/overview.spec.md",
                                            "setup_note": f"docs/tasks/{TASK}.setup.md"}},
                       git=GitFacts(), allow=SPEC.allow_commands, out_dir=root.parent / f"{root.name}.fb",
                       deadline_at=time.monotonic() + 60)
    res, _ = run_check(SPEC.units["setup"].gate, ctx)
    (f,) = [f for f in res.findings if f.criterion == "ts-set-fallback"]
    return f.status, str(f.fix)


def test_sss_ac1_the_setup_brief_tells_where_to_state_that_the_request_names_no_folder(tmp_path: Path) -> None:
    # SSS-AC1, AC 3 (guard: the brief sentence already exists and must not change)
    two = {"api/handlers.py": "def get():\n    return 1\n", "web/page.js": "export const p = 1\n"}
    sentence = f"under Not covered, that {routing.NAMES_NONE}"
    out, ex = _run(tmp_path / "none", two, "Answer 400 to a request with no id.")
    assert out is not None and out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)
    (prompt,) = ex.prompts("setup")
    assert sentence in prompt
    out, ex = _run(tmp_path / "named", two, REQUEST)
    assert out is not None and out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)
    assert all(routing.NAMES_NONE not in p for p in ex.prompts("setup"))
    files = {**THREE, "docs/specs/overview.spec.md": OVERVIEW, "docs/specs/api.spec.md": API}
    out, ex = _run(tmp_path / "overview", files, "The page in `web/page.js` shows the id.")
    assert out is not None and out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)
    assert all(routing.NAMES_NONE not in p for p in ex.prompts("setup"))


def test_sss_ac2_the_reason_under_not_covered_passes_in_any_letter_case(tmp_path: Path) -> None:
    # SSS-AC2, AC 1
    words = routing.NAMES_NONE
    capital = f"- {words[0].upper()}{words[1:]}, so every component is specified"
    assert _fallback(tmp_path / "a", reason=capital)[0] == "pass"
    broken = "- " + words.upper().replace("NAMES ", "NAMES\n    ")
    assert _fallback(tmp_path / "b", reason=broken)[0] == "pass"
    inside = f"- Because {words} here, all were read"
    assert _fallback(tmp_path / "c", reason=inside)[0] == "pass"


def test_sss_ac3_the_reason_outside_not_covered_fails(tmp_path: Path) -> None:
    # SSS-AC3, AC 2, AC 5 (the three model-free cases: a capitalised bullet passes, the reason only in another
    # section fails, no reason fails)
    words = routing.NAMES_NONE
    capital = f"- {words[0].upper()}{words[1:]}, so every component is specified"
    assert _fallback(tmp_path / "c", reason=capital)[0] == "pass"
    elsewhere = _fallback(tmp_path / "a", anomalies=f"- {routing.NAMES_NONE}")
    assert elsewhere[0] == "fail"
    assert _fallback(tmp_path / "b")[0] == "fail"


def test_sss_ac4_the_fix_names_not_covered_and_the_words_and_following_it_passes(tmp_path: Path) -> None:
    # SSS-AC4, AC 2, AC 4 (the one check whose fix a step could follow and still fail)
    status, fix = _fallback(tmp_path / "a")
    assert status == "fail" and "Not covered" in fix and routing.NAMES_NONE in fix
    words = routing.NAMES_NONE
    sentence = f"- {words[0].upper()}{words[1:]}, so every component is specified."
    assert _fallback(tmp_path / "b", reason=sentence)[0] == "pass"


def test_ts_set_later_a_second_task_in_a_listed_component_specifies_it_alone(tmp_path: Path) -> None:
    root = _repo(tmp_path, THREE)
    _written(root)
    assert routing.setup_due(root, "The page in `web/page.js` shows the id.") == {"setup_needed": "yes"}
    assert routing.setup_due(root, REQUEST) == {"setup_ready": "yes"}  # `api` has its spec: no setup
    got, items, scope = _listed(root, "The page in `web/page.js` shows the id.")
    assert items == ["web"] and (scope["mode"], scope["unspecified"]) == ("later", ["worker"])
    web = API.replace("# API", "# Web").replace("API-", "WEB-").replace("The API", "The page")
    _repo(root, {"docs/specs/web.spec.md": web,
                 "docs/specs/overview.spec.md": OVERVIEW.replace("- web (`web/`): no spec yet\n",
                                                                 "`docs/specs/web.spec.md` holds the page.\n"),
                 f"docs/tasks/{TASK}.setup.md": NOTE.format(task=TASK, reason="- None").replace(
                     "api: `docs/specs/api.spec.md`", "web: `docs/specs/web.spec.md`")})
    changed = ("docs/specs/web.spec.md", "docs/specs/overview.spec.md", f"docs/tasks/{TASK}.setup.md")
    assert _setup(root, changed=changed)["ts-set-later"] == ["pass"]
    assert _setup(root, changed=(*changed, "docs/specs/api.spec.md"))["ts-set-later"] == ["fail"]
    (root / "docs/specs/overview.spec.md").write_text(OVERVIEW, encoding="utf-8")
    assert "fail" in _setup(root, changed=changed)["ts-set-later"]


def test_capl_ac6_the_capability_list_names_each_component_with_no_spec_yet(tmp_path: Path) -> None:
    root = _repo(tmp_path, THREE)
    _written(root)
    routing.write_inventory(root)
    text = (root / routing.CAPABILITIES).read_text(encoding="utf-8")
    assert text.rstrip().endswith("## Components with no spec yet\n\n- web (`web/`): no spec yet\n"
                                  "- worker (`worker/`): no spec yet")
    (root / "docs/specs/overview.spec.md").write_text(OVERVIEW.replace("- web (`web/`): no spec yet\n- worker "
                                                                       "(`worker/`): no spec yet\n", ""))
    routing.write_inventory(root)
    assert "no spec yet" not in (root / routing.CAPABILITIES).read_text(encoding="utf-8")


def scoped(ctx: Any) -> dict[str, str]:
    return routing.setup_due(Path(ctx.workdir), routing.request_text(ctx))


def _run(tmp_path: Path, files: dict[str, str], request: str) -> tuple[Any, pr.Stand]:
    repo = pr._repo(tmp_path / "repo", files)
    ex = pr.Stand(gaps=0)
    reg = Registry()
    reg.register(ex)
    spec = pr._spec(pr.needed)
    script = spec.units["prepare"].script
    assert script is not None
    prepare = dataclasses.replace(spec.units["prepare"], script=dataclasses.replace(
        script, call=CallableRef(module=__name__, qualname="scoped", func=scoped)))
    spec = dataclasses.replace(spec, units={**spec.units, "prepare": prepare})
    settings = RunSettings(sleep=lambda s: None, flags={"code_mode.arm": "single"})
    return start(spec, TASK, {"request": request}, repo, reg, settings), ex


def test_ts_set_scope_a_first_run_reads_only_the_component_the_request_names(tmp_path: Path) -> None:
    out, ex = _run(tmp_path, THREE, REQUEST)
    assert out is not None and out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)
    assert [s["item"] for s in ex.sessions if (s["kind"], s["unit"]) == ("step", "read_component")] == ["api"]
    (prompt,) = ex.prompts("setup")
    assert "Specify only these component folders, which the request names: `api/`" in prompt
    assert "`web/`, `worker/`" in prompt


def test_ts_set_later_a_run_on_a_set_up_repository_in_a_listed_component_specifies_it(tmp_path: Path) -> None:
    files = {**THREE, "docs/specs/overview.spec.md": OVERVIEW, "docs/specs/api.spec.md": API}
    out, ex = _run(tmp_path, files, "The page in `web/page.js` shows the id.")
    assert out is not None and out.exit_code is ExitCode.FINISHED, getattr(out, "message", None)
    assert [s["item"] for s in ex.sessions if (s["kind"], s["unit"]) == ("step", "read_component")] == ["web"]
    (prompt,) = ex.prompts("setup")
    assert "The overview exists. Specify only these component folders" in prompt and "`web/`" in prompt
    out2, ex2 = _run(tmp_path / "again", files, REQUEST)
    assert out2 is not None and ex2.count("step", "setup") == 0 and ex2.count("step", "read_component") == 0
