"""The gate design rules as data with their checks (GDR-B1 to GDR-B5; GDR-AC1, GDR-AC2, GDR-AC3). The names a package
declares are read from packages built in `tmp_path` and from the packages found under the repository's `plugins`."""

from __future__ import annotations

import dataclasses
import re
from pathlib import Path

from tempergraph import gate_design_rules as gdr
from tempergraph.package.loader import PackageNotLoaded, load_package

from .fixtures.packages import minimal_package

PLUGINS = Path(__file__).resolve().parents[3]
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


def rule(rid: str, sentence: str = "A gate does one thing.", test: str = "Count the things a gate does.",
         audit_rule: str | None = None) -> gdr.Rule:
    return gdr.Rule(id=rid, sentence=sentence, test=test, audit_rule=audit_rule)


def make_set(rules: list[gdr.Rule], *, version: int = 1, retired: tuple[str, ...] = ()) -> gdr.RuleSet:
    """A set whose digest is the one of its records, so only the check under test can fail."""
    return gdr.RuleSet(version=version, digest=gdr.records_digest(rules), retired=retired, rules=tuple(rules))


def package_names(plugins: Path) -> tuple[dict[str, list[str]], list[str]]:
    """`(name -> packages that declare it, failures)`: the workflow, unit, criterion and artifact names of each package
    found under `plugins` by its `tempergraph.json`, read in the way of `boundary_scan.declared`."""
    names: dict[str, list[str]] = {}
    failures: list[str] = []
    roots = sorted(p.parent for p in plugins.glob("*/tempergraph.json"))
    if not roots:
        return names, [f"no package found under {plugins}: the check would read nothing"]
    for root in roots:
        try:
            spec = load_package(root).spec
        except PackageNotLoaded as exc:
            failures.append(f"{root.name}: the package could not be loaded ({exc})")
            continue
        found = {spec.name}
        for unit_name, unit in spec.units.items():
            found.add(unit_name)
            found.update(c.id for c in unit.gate.criteria if c.id)
            if unit.step is not None:
                found.update(unit.step.produces)
        outcome = getattr(spec, "outcome", None)
        found.update(c.id for c in getattr(outcome, "final", ()) if getattr(c, "id", None))
        for name in found:
            if name:
                names.setdefault(str(name), []).append(root.name)
    return names, failures


# GDR-AC1 (GDR-B1, GDR-B2): the schema of the shipped set
def test_gdr_ac1_every_record_of_the_shipped_set_holds_id_sentence_and_test() -> None:
    shipped = gdr.load()
    assert shipped.rules, "the shipped set holds no record"
    for record in shipped.rules:
        assert KEBAB.match(record.id), record.id
        assert record.sentence.strip(), record.id
        assert record.test.strip(), record.id


def test_gdr_ac1_the_shipped_set_holds_one_whole_number_version_of_at_least_one() -> None:
    version = gdr.load().version
    assert isinstance(version, int) and not isinstance(version, bool)
    assert version >= 1


def test_gdr_ac1_the_shipped_set_passes_the_id_check() -> None:
    assert gdr.check_ids(gdr.load()) == []


# GDR-AC1 (GDR-B3): an id is never reused
def test_gdr_ac1_two_records_of_one_id_fail_and_name_the_id() -> None:
    got = gdr.check_ids(make_set([rule("one-thing"), rule("other-thing"), rule("one-thing")]))
    assert got, "two records of one id passed"
    assert any("one-thing" in line for line in got)
    assert not any("other-thing" in line for line in got)


def test_gdr_ac1_a_retired_id_held_by_a_record_fails_and_names_the_id() -> None:
    got = gdr.check_ids(make_set([rule("kept-rule"), rule("old-rule")], retired=("old-rule",)))
    assert got
    assert any("old-rule" in line for line in got)


def test_gdr_ac1_different_ids_and_none_retired_pass() -> None:
    assert gdr.check_ids(make_set([rule("first-rule"), rule("second-rule")], retired=("gone-rule",))) == []


# GDR-AC2 (GDR-B4): a change of rules needs a new version
def test_gdr_ac2_a_reworded_sentence_under_an_unchanged_version_fails_and_names_the_set() -> None:
    original = make_set([rule("first-rule", "Say it once."), rule("second-rule")], version=3)
    reworded = dataclasses.replace(original, rules=(rule("first-rule", "Say it twice."), original.rules[1]))
    assert reworded.version == 3 and reworded.digest == original.digest
    got = gdr.check_digest(reworded)
    assert got
    assert any(reworded.name in line for line in got)
    assert any(gdr.records_digest(list(reworded.rules)) in line for line in got), "the message gives the digest to write"
    assert gdr.check_digest(original) == []


def test_gdr_ac2_the_reworded_records_under_version_four_with_their_digest_pass() -> None:
    records = [rule("first-rule", "Say it twice."), rule("second-rule")]
    assert gdr.check_digest(make_set(records, version=4)) == []


def test_gdr_ac2_the_digest_follows_the_order_and_the_text_of_the_records() -> None:
    a, b = rule("first-rule"), rule("second-rule")
    assert gdr.records_digest([a, b]) == gdr.records_digest([a, b])
    assert gdr.records_digest([a, b]) != gdr.records_digest([b, a])
    assert gdr.records_digest([a]) != gdr.records_digest([rule("first-rule", test="Another test.")])


def test_gdr_ac2_the_shipped_digest_equals_the_digest_of_its_records() -> None:
    shipped = gdr.load()
    assert shipped.digest == gdr.records_digest(list(shipped.rules)), (
        f"write digest {gdr.records_digest(list(shipped.rules))} and raise the version")
    assert gdr.check_digest(shipped) == []


# GDR-AC3 (GDR-B5): no record names a package's thing
def test_gdr_ac3_records_that_hold_a_package_s_names_fail_and_name_each_record_and_name(tmp_path: Path) -> None:
    plugins = tmp_path / "plugins"
    minimal_package(plugins, name="zorblax-flow")
    names, failures = package_names(plugins)
    assert failures == []
    assert {"zorblax-flow", "draft", "rn-sections", "notes"} <= set(names)
    records = [
        rule("by-span", "Read the `draft` of the run."),
        rule("by-identifier", "A criterion like rn-sections is checked."),
        rule("by-underscore", "Open zorblax_flow now.", "Name zorblax-flow whole."),
        rule("clean-rule", "Read the `consumer` field."),
    ]
    got = gdr.check_names(make_set(records), names)
    text = "\n".join(got)
    assert "by-span" in text and "draft" in text
    assert "by-identifier" in text and "rn-sections" in text
    assert "by-underscore" in text and "zorblax-flow" in text
    assert "clean-rule" not in text


def test_gdr_ac3_ordinary_words_equal_to_a_unit_name_without_a_code_span_pass(tmp_path: Path) -> None:
    plugins = tmp_path / "plugins"
    minimal_package(plugins, name="zorblax-flow")
    names, _ = package_names(plugins)
    records = [rule("plain-words", "Write the draft and keep the notes short.", "Read the notes of a draft.")]
    assert gdr.check_names(make_set(records), names) == []


# GDR-AC4 (GDR-B6, GDR-B7): one rendering, and the skill's reference equal to it
REFERENCE = PLUGINS / "tempergraph" / "skills" / "author" / "references" / "gate-design-rules.md"


def test_gdr_ac4_a_set_at_version_three_renders_its_version_and_each_rule_in_record_order() -> None:
    records = [rule("first-rule", "Say it once.", "Count the sayings.", audit_rule="some-audit-rule"),
               rule("second-rule", "Say it well.", "Read the saying.")]
    text = gdr.render(make_set(records, version=3))
    assert "3" in text.splitlines()[0]
    assert text.index("first-rule") < text.index("second-rule")
    for held in ("Say it once.", "Count the sayings.", "some-audit-rule", "Say it well.", "Read the saying."):
        assert held in text
    assert text.count("some-audit-rule") == 1, "a rule with no audit rule names none"


def test_gdr_ac4_two_renderings_of_one_set_are_equal() -> None:
    one = make_set([rule("first-rule"), rule("second-rule")], version=3)
    assert gdr.render(one) == gdr.render(one)
    assert gdr.render_shipped() == gdr.render(gdr.load())


def test_gdr_ac4_the_skill_s_reference_equals_the_rendering_of_the_shipped_set() -> None:
    assert REFERENCE.is_file(), f"the reference {REFERENCE} is missing"
    assert REFERENCE.read_text(encoding="utf-8") == gdr.render_shipped(), (
        f"the reference {REFERENCE} differs from the rendering of the shipped set; write the rendering to it")


def test_gdr_ac1_every_audit_rule_of_the_shipped_set_is_an_info_rule_of_the_catalog() -> None:
    from tempergraph.audit.catalog import BY_ID, PARAMS

    held = [r.audit_rule for r in gdr.load().rules if r.audit_rule]
    assert len(held) == 5
    for rid in held:
        assert rid in BY_ID, f"the audit rule {rid} is not in the catalog"
        r = BY_ID[rid]
        assert (r.severity, r.family, r.spec) == ("info", "C1", "GDR"), rid
    p = PARAMS["judge_own_criteria"]
    assert p.default == 5 and p.source


def test_gdr_ac3_the_shipped_set_passes_against_the_packages_found_under_plugins() -> None:
    names, failures = package_names(PLUGINS)
    assert failures == [], failures
    assert names, "no package name was read"
    assert gdr.check_names(gdr.load(), names) == []
