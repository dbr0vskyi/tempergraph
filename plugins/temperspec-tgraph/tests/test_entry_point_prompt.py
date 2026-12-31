"""How the code prompt and the phase prompt tell the session to start the test that carries a criterion's id at a public entry point (CRT-B18).
Each phrase is matched in lower case with spacing ignored, inside step 3 of the prompt that holds it."""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

import test_package_facts as pf

ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"
SPECS = ROOT / "docs" / "specs"
NAMES = ("code.md", "phase.md")
STEP = 3

SAYS: tuple[str, ...] = (
    "start the test that carries a criterion's id at the public entry point that reaches the criterion's result",
    "(a command, a start or a resume of a run, a request, an exported function of an interface)",
    "hand it no input the system derives itself",
    "a test that starts below the entry point passes while the entry point is broken",
    "give a reason instead of a test through an entry point only when no public entry point reaches the result",
    "other tests of the same behaviour may start lower",
)


def _norm(text: str) -> str:
    return " ".join(text.split()).lower()


def _step(name: str, number: int, prompts: Path = PROMPTS) -> str | None:
    """The numbered step line of a prompt, or None when the file or the step is absent."""
    path = prompts / name
    if not path.is_file():
        return None
    found = [ln for ln in path.read_text(encoding="utf-8").splitlines() if ln.startswith(f"{number}. ")]
    return _norm(found[0]) if len(found) == 1 else None


def lacking(prompts: Path = PROMPTS) -> dict[str, list[str]]:
    """For each prompt, the phrases that step 3 lacks (or one line saying that the file or the step is absent)."""
    result: dict[str, list[str]] = {}
    for name in NAMES:
        step = _step(name, STEP, prompts)
        result[name] = [f"no step {STEP} in {name}"] if step is None else [p for p in SAYS if p not in step]
    return result


def _copy_without(tmp_path: Path, phrase: str) -> Path:
    dest = tmp_path / "prompts"
    shutil.copytree(PROMPTS, dest)
    pattern = re.compile(r"\s+".join(re.escape(w) for w in phrase.split()), re.IGNORECASE)
    for name in NAMES:
        file = dest / name
        file.write_text(pattern.sub("", file.read_text(encoding="utf-8")), encoding="utf-8")
    return dest


def _sentences(step: str) -> list[str]:
    return re.split(r"(?<=\.)\s+", step)


def _find(node: object, key: str, value: str) -> list[dict]:
    found: list[dict] = []
    if isinstance(node, dict):
        if node.get(key) == value:
            found.append(node)
        for child in node.values():
            found += _find(child, key, value)
    elif isinstance(node, list):
        for child in node:
            found += _find(child, key, value)
    return found


def test_crt_ac19_both_prompts_tell_the_session_to_start_the_test_at_a_public_entry_point(
    tmp_path: Path,
) -> None:  # CRT-AC19, AC 1, AC 2, AC 4
    assert lacking() == {name: [] for name in NAMES}
    for name in NAMES:
        step = _step(name, STEP)
        assert step is not None, name
        for phrase in SAYS:
            assert step.count(phrase) == 1, (name, phrase)
    for n, phrase in enumerate(SAYS):
        dest = _copy_without(tmp_path / f"without-{n}", phrase)
        assert lacking(dest) == {name: [phrase] for name in NAMES}, phrase
    empty = tmp_path / "empty"
    empty.mkdir()
    assert all(len(missing) == 1 for missing in lacking(empty).values())
    for name in NAMES:
        step = _step(name, STEP) or ""
        examples = next(s for s in _sentences(step) if SAYS[1] in s)
        for word in ("python", "pytest", "javascript", "java ", "npm", "http", "git", "cargo", "docker"):
            assert word not in examples, (name, word)
        assert not re.search(r"\.(py|js|ts|java|go|rs|md|json)\b", examples), name
        whole = _norm((PROMPTS / name).read_text(encoding="utf-8"))
        for claim in ("every test must start", "every test starts", "all tests start", "each test starts"):
            assert claim not in whole, (name, claim)


def test_the_rules_of_step_3_and_the_report_step_stay_and_say_nothing_twice() -> None:  # AC 3
    kept = (pf.SAYS["ts-code-onetest"][1] + pf.SAYS["ts-code-carries"][1] + pf.SAYS["ts-code-taskid"][1])
    for name in NAMES:
        step = _step(name, STEP)
        assert step is not None, name
        for phrase in kept:
            assert phrase in step, (name, phrase)
        sentences = _sentences(step)
        assert len(sentences) == len(set(sentences)), [s for s in sentences if sentences.count(s) > 1]
        whole = _norm((PROMPTS / name).read_text(encoding="utf-8"))
        assert whole.count("derives itself") == 1, name
    step3, step8 = _step("code.md", 3), _step("code.md", 8)
    assert step3 is not None and step8 is not None
    for phrase in ("rows table", "one sentence", "public entry point", "as step 3 says"):
        assert phrase in step8, phrase
    assert pf.SAYS["ts-code-taskid-report"][1][0] in step8
    assert "what a user or a caller runs" not in step8
    assert not set(_sentences(step3)) & set(_sentences(step8))


def test_the_criterion_the_judge_and_the_spec_stay_as_they_are() -> None:  # AC 5, AC 6, AC 7
    outcome = json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))
    entry = _find(outcome, "id", "ts-code-entry")
    assert len(entry) == 1
    criterion = entry[0]
    assert criterion["severity"] == "blocker" and criterion["verified_by"] == "judge"
    assert criterion["text"] == (
        "Each acceptance criterion of the task has a named test that starts at a public entry point, "
        "or a reason of one sentence that no public entry point contradicts (CRT-B13, CRT-B14)")
    scale = criterion["verifier"]["scale"]
    assert scale["met"] == ("each criterion has a named test that starts at a public entry point, "
                            "or a reason that no entry point contradicts")
    assert scale["partial"] == "a named test was not read to the call it starts at"
    assert scale["unmet"] == ("a criterion has no test through a public entry point "
                              "and no reason that stands")
    brief = _norm((ROOT / "judges" / "code.md").read_text(encoding="utf-8"))
    assert ("a test starting at a command, a request, a start or resume of a run or an exported function of an "
            "interface is through a public entry point; one that hands a function an input the system derives "
            "itself is not") in brief
    texts = {f: f.read_text(encoding="utf-8") for f in sorted(SPECS.glob("*.spec.md"))}
    owner = SPECS / "criterion-tests.spec.md"
    headings = [f.name for f, t in texts.items() if re.search(r"^### CRT-B18 ", t, re.MULTILINE)]
    assert headings == [owner.name]
    defined = [f.name for f, t in texts.items() if re.search(r"^- CRT-AC19 \(CRT-B18\)", t, re.MULTILINE)]
    assert defined == [owner.name]
    for pattern in (r"^### CRT-B19 ", r"^- CRT-AC20 "):
        defined = [f.name for f, t in texts.items() if re.search(pattern, t, re.MULTILINE)]
        assert defined == [owner.name], pattern
    for name in (owner.name, "phase-tests.spec.md", "session-record-checks.spec.md", "phase-coding.spec.md"):
        text = (SPECS / name).read_text(encoding="utf-8")
        assert len(text.splitlines()) <= 400, name
        assert len(text.encode("utf-8")) <= 30_720, name
