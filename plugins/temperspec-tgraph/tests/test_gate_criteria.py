"""GCR-B1 to GCR-B3: a gate holds no package fact; each package fact is a row of section 7 of its step's spec, apart from
the acceptance criteria; and a test of the package carries each row's id. `AC <n>` are the task's."""

from __future__ import annotations

import ast
import io
import json
import re
import tokenize
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SPECS = ROOT / "docs" / "specs"
TESTS = Path(__file__).resolve().parent
SELF = Path(__file__).resolve().name

ROW = re.compile(r"^- \[[ x]\] (ts-[a-z0-9-]+)(?: |$)", re.MULTILINE)
AC_ROW = re.compile(r"^- (?:\[[ x]\] )?([A-Za-z0-9-]+?)(?: \(|\s|$)", re.MULTILINE)


def _section(text: str, heading: str) -> str:
    """The body of the `## ` section whose heading holds `heading`, or an empty string."""
    parts = re.split(r"^## ", text, flags=re.MULTILINE)
    for part in parts[1:]:
        if heading in part.splitlines()[0]:
            return "\n".join(part.splitlines()[1:])
    return ""


def package_fact_ids(text: str) -> list[str]:
    return ROW.findall(_section(text, "7. Package facts"))


def criterion_ids(text: str) -> list[str]:
    ids = ROW.findall(_section(text, "6. Acceptance criteria"))
    ids += re.findall(r"^- ([A-Z0-9]+-AC\d+)", _section(text, "Acceptance criteria"), flags=re.MULTILINE)
    return ids


def spec_texts(folder: Path = SPECS) -> dict[str, str]:
    return {p.name: p.read_text(encoding="utf-8") for p in sorted(folder.glob("*.spec.md"))}


def all_facts() -> dict[str, list[str]]:
    """Section 7 id -> the specs that hold it."""
    held: dict[str, list[str]] = {}
    for name, text in spec_texts().items():
        for cid in package_fact_ids(text):
            held.setdefault(cid, []).append(name)
    return held


def declared_ids(doc: dict[str, Any]) -> list[str]:
    """Every criterion id of an outcome document: the final gate and the gate of each step."""
    ids = [c["id"] for c in doc.get("final", [])]
    for unit in doc.get("intermediate", {}).values():
        ids += [c["id"] for c in unit.get("criteria", [])]
    return ids


def outcome() -> dict[str, Any]:
    return json.loads((ROOT / "outcome.json").read_text(encoding="utf-8"))  # type: ignore[no-any-return]


def facts_in_outcome(doc: dict[str, Any], facts: Any) -> list[str]:
    return sorted(set(declared_ids(doc)) & set(facts))


def facts_in_both_sections(text: str) -> list[str]:
    return sorted(set(package_fact_ids(text)) & set(criterion_ids(text)))


def carriers(folder: Path = TESTS) -> dict[str, set[str]]:
    """For each test file, the words of the comments and names of its tests that are not marked skip or xfail."""
    out: dict[str, set[str]] = {}
    for path in sorted(folder.glob("test_*.py")):
        if path.name == SELF:
            continue
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines()
        comments: dict[int, str] = {}
        for tok in tokenize.generate_tokens(io.StringIO(source).readline):
            if tok.type == tokenize.COMMENT:
                comments[tok.start[0]] = tok.string
        words: set[str] = set()
        for node in ast.walk(ast.parse(source)):
            if not isinstance(node, ast.FunctionDef) or not node.name.startswith("test_"):
                continue
            decorators = " ".join(ast.get_source_segment(source, d) or "" for d in node.decorator_list)
            if re.search(r"\b(skip|skipif|xfail)\b", decorators):
                continue
            first = min([node.lineno] + [d.lineno for d in node.decorator_list])
            while first > 1 and lines[first - 2].lstrip().startswith("#"):
                first -= 1
            text = " ".join(c for n, c in comments.items() if first <= n <= (node.end_lineno or n))
            for named in re.findall(r"(?<![a-z0-9])ts(?:_[a-z0-9]+)+", node.name):
                words.add(named.replace("_", "-"))
            words.update(re.findall(r"(?<![a-z0-9-])ts-[a-z0-9]+(?:-[a-z0-9]+)*", text))
        out[path.name] = words
    return out


def uncarried(ids: Any, folder: Path = TESTS) -> list[str]:
    seen: set[str] = set().union(*carriers(folder).values()) if carriers(folder) else set()
    return sorted(i for i in ids if i not in seen)


def test_gcr_ac1_ac_1_no_gate_criterion_and_no_brief_holds_a_package_fact() -> None:  # GCR-AC1, AC 1
    held = all_facts()
    # 26 rows of a section 7; the 27th, `ts-rev-step`, is stated by IRV-B9, IRV-B10 and IRV-B27 of the review spec
    assert len(held) == 26
    facts = {*held, "ts-rev-step"}
    assert facts_in_outcome(outcome(), facts) == []
    for brief in sorted((ROOT / "judges").glob("*.md")):
        text = brief.read_text(encoding="utf-8")
        assert [i for i in facts if i in text] == [], brief.name
    stance = outcome()["judge"]["stance"]
    assert [i for i in facts if i in stance] == []
    for cid, specs in held.items():
        assert len(specs) == 1, (cid, specs)


def test_gcr_ac1_a_synthetic_outcome_that_holds_a_package_fact_is_refused_naming_it() -> None:  # GCR-AC1
    doc = {"final": [{"id": "ts-committed"}],
           "intermediate": {"code": {"criteria": [{"id": "ts-code-verify"}, {"id": "ts-code-once"}]}}}
    assert facts_in_outcome(doc, all_facts()) == ["ts-code-once"]
    clean = {"final": [{"id": "ts-committed"}], "intermediate": {"code": {"criteria": [{"id": "ts-code-verify"}]}}}
    assert facts_in_outcome(clean, all_facts()) == []


def test_gcr_ac2_no_package_fact_is_also_an_acceptance_criterion_and_no_empty_section_7() -> None:  # GCR-AC2
    for name, text in spec_texts().items():
        assert facts_in_both_sections(text) == [], name
        if not package_fact_ids(text):
            assert "## 7. Package facts" not in text, name
    assert "## 7. Package facts" not in spec_texts()["independent-review.spec.md"]


def test_gcr_ac2_a_spec_that_holds_an_id_in_both_sections_is_refused() -> None:  # GCR-AC2
    text = ("# x\n\n## 6. Acceptance criteria\n\n- [ ] ts-x-one A thing\n\n"
            "## 7. Package facts\n\n- [ ] ts-x-one The same thing\n- [ ] ts-x-two Another\n")
    assert facts_in_both_sections(text) == ["ts-x-one"]
    ok = text.replace("- [ ] ts-x-one The same thing\n", "")
    assert facts_in_both_sections(ok) == []


def test_gcr_ac3_every_package_fact_is_carried_by_a_test_that_runs() -> None:  # GCR-AC3
    assert uncarried(all_facts()) == []


def test_gcr_ac3_a_scratch_folder_that_lacks_an_id_or_skips_it_is_refused_naming_it(tmp_path: Path) -> None:
    # GCR-AC3
    (tmp_path / "test_a.py").write_text(
        "def test_one() -> None:  # ts-a-one\n    pass\n\n\n"
        "import pytest\n\n\n@pytest.mark.skip\ndef test_two() -> None:  # ts-a-two\n    pass\n\n\n"
        "# ts-a-three\ndef test_three() -> None:\n    pass\n\n\n"
        "def test_ts_a_four() -> None:\n    pass\n", encoding="utf-8")
    ids = ["ts-a-one", "ts-a-two", "ts-a-three", "ts-a-four", "ts-a-five"]
    assert uncarried(ids, tmp_path) == ["ts-a-five", "ts-a-two"]
