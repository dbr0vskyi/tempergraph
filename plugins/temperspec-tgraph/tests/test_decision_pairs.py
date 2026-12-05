"""Task d3: the discovery check reads every decision record and spec of the workspace. A run that writes a record
replacing another leaves no spec naming the replaced record (ts-dis-adrspecs, ABH-B21); two records of which one names
the other and that do not stand beside each other are a lead (ts-dis-adrpair, ABH-B18); a record the check cannot read
is a lead that says not read and sits in no pair (ts-dis-adrunread). A pair is reported in a run that bears on it:
the run wrote one of the two records, or a spec it wrote names one. `AC <n>` are the task's."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import test_decision_accepted as acc

OLD, OTHER, NEW = acc.OLD, acc.OTHER, acc.NEW
SPEC_A = "docs/specs/alpha.spec.md"
SPEC_B = "docs/specs/beta.spec.md"
A_TO_B = acc.A_TO_B
B_TO_A = acc.B_TO_A
REPLACES_OLD = "This replaces [the older record](the-older-choice.adr.md) whole."


def _spec(*lines: str) -> str:
    return "# Alpha\n\n" + "\n".join(lines) + "\n"


def _replacing(context: str = REPLACES_OLD) -> str:
    return acc._newer(context)


def _gate(work: Path, base_files: dict[str, str], run_files: dict[str, str], *, base: bool = True) -> list[Any]:
    """The real discovery gate on a repository whose base commit holds `base_files` and whose workspace then gets
    `run_files` (the records and specs as a run writes them)."""
    sha = acc._repo(work, base_files)
    for path, text in run_files.items():
        acc._write(work, path, text)
    changed = tuple(run_files)
    if base:
        return acc._run(work, *changed, base=sha)
    return acc._run(work, git=acc.GitFacts(changed_paths=(acc.HAND, *changed)))


def _bad(found: list[Any], criterion: str) -> list[Any]:
    return [f for f in acc._named(found, criterion) if f.status != "pass"]


def _statuses(found: list[Any], criterion: str) -> list[str]:
    return [f.status for f in acc._named(found, criterion)]


# -- the spec-side check --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("naming", ["[the older record](../adr/the-older-choice.adr.md)", "`docs/adr/the-older-choice.adr.md`"])
def test_a_spec_left_naming_the_replaced_record_fails_with_the_three_paths(tmp_path: Path, naming: str) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3
    spec = _spec(f"Read {naming} for the reason.")
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT, SPEC_A: spec}, {NEW: _replacing()})
    bad = _bad(found, "ts-dis-adrspecs")
    assert [f.status for f in bad] == ["fail"]
    text = f"{bad[0].place} {bad[0].message} {bad[0].fix}"
    assert SPEC_A in text and OLD in text and NEW in text


def test_a_spec_that_named_the_replaced_record_on_the_base_and_not_the_new_one_fails(tmp_path: Path) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3
    base_spec = _spec("Read `docs/adr/the-older-choice.adr.md`.")
    run_spec = _spec("The reason is stated elsewhere.")
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT, SPEC_A: base_spec}, {NEW: _replacing(), SPEC_A: run_spec})
    bad = _bad(found, "ts-dis-adrspecs")
    assert [f.status for f in bad] == ["fail"]
    text = f"{bad[0].place} {bad[0].message} {bad[0].fix}"
    assert SPEC_A in text and OLD in text and NEW in text


def test_a_spec_changed_to_name_the_new_record_and_not_the_old_one_passes(tmp_path: Path) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3
    base_spec = _spec("Read `docs/adr/the-older-choice.adr.md`.")
    run_spec = _spec("Read `docs/adr/the-newer-choice.adr.md`.")
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT, SPEC_A: base_spec}, {NEW: _replacing(), SPEC_A: run_spec})
    assert _statuses(found, "ts-dis-adrspecs") == ["pass"]


def test_a_spec_that_mentions_only_the_title_of_the_replaced_record_passes(tmp_path: Path) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3
    spec = _spec("The decision called The older choice is the reason.")
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT, SPEC_A: spec}, {NEW: _replacing()})
    assert _statuses(found, "ts-dis-adrspecs") == ["pass"]


def test_with_no_base_commit_the_comparison_with_the_base_is_skipped_and_the_other_half_runs(tmp_path: Path) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3
    quiet = _gate(tmp_path / "a", {OLD: acc.OLD_TEXT, SPEC_A: _spec("Nothing named.")},
                  {NEW: _replacing()}, base=False)
    assert _statuses(quiet, "ts-dis-adrspecs") == ["pass"]
    naming = _gate(tmp_path / "b", {OLD: acc.OLD_TEXT, SPEC_A: _spec("Read `docs/adr/the-older-choice.adr.md`.")},
                   {NEW: _replacing()}, base=False)
    assert [f.status for f in _bad(naming, "ts-dis-adrspecs")] == ["fail"]


def test_a_run_that_replaced_no_record_and_a_workspace_with_no_record_are_n_a(tmp_path: Path) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3
    found = _gate(tmp_path / "a", {OLD: acc.OLD_TEXT, SPEC_A: _spec("Read `docs/adr/the-older-choice.adr.md`.")},
                  {SPEC_B: _spec("Changed.")})
    spec_side = acc._named(found, "ts-dis-adrspecs")
    assert [f.status for f in spec_side] == ["n_a"] and spec_side[0].message
    empty = _gate(tmp_path / "b", {SPEC_A: _spec("Nothing.")}, {SPEC_B: _spec("Changed.")})
    assert [f.status for f in acc._named(empty, "ts-dis-adrspecs")] == ["n_a"]


def test_a_record_that_replaces_two_records_is_checked_for_each(tmp_path: Path) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3
    context = ("This replaces [the older record](the-older-choice.adr.md) whole and replaces "
               "`docs/adr/another-older-choice.adr.md` whole.")
    spec = _spec("Read `docs/adr/the-older-choice.adr.md` and `docs/adr/another-older-choice.adr.md`.")
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT, OTHER: acc.OTHER_TEXT, SPEC_A: spec}, {NEW: _replacing(context)})
    text = " ".join(f"{f.place} {f.message} {f.fix}" for f in _bad(found, "ts-dis-adrspecs"))
    assert OLD in text and OTHER in text and NEW in text
    assert len(_bad(found, "ts-dis-adrspecs")) == 2


def test_a_record_that_already_replaced_a_record_on_the_base_is_no_replacement_the_run_wrote(tmp_path: Path) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3
    base_files = {OLD: acc.OLD_TEXT, NEW: _replacing(), SPEC_A: _spec("Read `docs/adr/the-older-choice.adr.md`.")}
    found = _gate(tmp_path, base_files, {NEW: acc._under_title(_replacing(), acc.POINTER)})
    spec_side = acc._named(found, "ts-dis-adrspecs")
    assert [f.status for f in spec_side] == ["n_a"] and spec_side[0].message


def test_a_run_that_rewrites_the_replacing_sentence_of_a_base_record_to_another_record_is_checked(tmp_path: Path) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3
    base_files = {OLD: acc.OLD_TEXT, OTHER: acc.OTHER_TEXT, NEW: _replacing(),
                  SPEC_A: _spec("Read `docs/adr/another-older-choice.adr.md`.")}
    again = _replacing("This replaces `docs/adr/another-older-choice.adr.md` whole.")
    found = _gate(tmp_path, base_files, {NEW: again})
    bad = _bad(found, "ts-dis-adrspecs")
    assert [f.status for f in bad] == ["fail"]
    assert OTHER in f"{bad[0].place} {bad[0].message}"


def test_the_spec_side_finding_fails_the_gate(tmp_path: Path) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT, SPEC_A: _spec("Read `docs/adr/the-older-choice.adr.md`.")},
                  {NEW: _replacing()})
    assert any(f.criterion == "ts-dis-adrspecs" and f.status == "fail" for f in found)


# -- the findings on long paths: the engine clips a finding's place, message and fix at 200 characters each --------

LONG_FOLDER = "packages/a-folder-of-a-large-product/docs"
LONG_OLD = f"{LONG_FOLDER}/adr/{'-'.join(['the-older-choice-of-a-long-title'] * 2)}.adr.md"
LONG_NEW = f"{LONG_FOLDER}/adr/{'-'.join(['the-newer-choice-of-a-long-title'] * 2)}.adr.md"
LONG_SPEC = f"{LONG_FOLDER}/specs/{'-'.join(['a-component-of-a-long-name'] * 2)}-and-its-parts.spec.md"


def _whole(finding: Any) -> str:
    return f"{finding.place} {finding.message} {finding.fix}"


def test_the_long_paths_are_as_long_as_a_real_record_path() -> None:
    # ts-dis-adrspecs, ts-dis-adrpair: the fixture of the two tests below
    assert all(118 <= len(p) <= 125 for p in (LONG_OLD, LONG_NEW, LONG_SPEC)), [len(LONG_OLD), len(LONG_NEW), len(LONG_SPEC)]


@pytest.mark.parametrize("base_names", [False, True])
def test_a_spec_side_failure_keeps_the_three_paths_and_what_to_do_on_long_paths(tmp_path: Path, base_names: bool) -> None:
    # ABH-AC12, ts-dis-adrspecs, AC 3: `_gate` runs the engine's `run_check`, which clips each field
    naming = _spec(f"Read `{LONG_OLD}` for the reason.")
    run_files = {LONG_NEW: _replacing(f"This replaces `{LONG_OLD}` whole.")}
    if base_names:
        run_files[LONG_SPEC] = _spec("The reason is stated elsewhere.")
    found = _gate(tmp_path, {LONG_OLD: acc.OLD_TEXT, LONG_SPEC: naming}, run_files)
    bad = _bad(found, "ts-dis-adrspecs")
    assert [f.status for f in bad] == ["fail"]
    assert all(len(x) <= 200 for x in (bad[0].place, bad[0].message, bad[0].fix))
    text = _whole(bad[0])
    assert LONG_SPEC in text and f"`{LONG_OLD}`" in text and f"`{LONG_NEW}`" in text
    assert "is replaced" in bad[0].message and bad[0].message.endswith(("still names it", "now names neither record"))
    assert bad[0].fix.endswith("replaces it: state its decision and name it, not the replaced record")


def test_a_pair_lead_keeps_both_paths_the_harm_and_what_to_do_on_long_paths(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4: both paths whole and the harm, after the engine's clip
    named = acc._newer(f"It builds on `{LONG_OLD}`.")
    found = _gate(tmp_path, {LONG_OLD: acc.OLD_TEXT}, {LONG_NEW: named})
    bad = _bad(found, "ts-dis-adrpair")
    assert [f.status for f in bad] == ["maybe"]
    assert all(len(x) <= 200 for x in (bad[0].place, bad[0].message, bad[0].fix))
    text = _whole(bad[0])
    assert LONG_OLD in text and LONG_NEW in text
    assert "may disagree, each read without the other" in bad[0].fix
    assert "pointer line" in bad[0].fix and bad[0].fix.endswith("replace one whole with the other")
    assert bad[0].message.endswith("no pointer line each way")


# -- the pair check --------------------------------------------------------------------------------------------------


def test_two_records_beside_each_other_with_a_line_in_each_give_no_finding(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4, AC 5
    records = acc._beside_pair("Draws a boundary beside `docs/adr/the-older-choice.adr.md`.")
    found = _gate(tmp_path, {OLD: records[OLD]}, {NEW: records[NEW]})
    assert _bad(found, "ts-dis-adrpair") == []
    assert _statuses(found, "ts-dis-adrpair") == ["pass"]


def test_a_replaced_record_and_the_record_that_replaces_it_give_no_finding(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4, AC 5
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT}, {NEW: _replacing()})
    assert _bad(found, "ts-dis-adrpair") == []
    assert _statuses(found, "ts-dis-adrpair") == ["pass"]


@pytest.mark.parametrize("how", ["link", "code span", "pointer line"])
def test_a_record_that_names_another_with_no_line_back_gives_one_maybe_with_both_paths(tmp_path: Path, how: str) -> None:
    # ts-dis-adrpair, AC 4, AC 5
    if how == "link":
        named = acc._newer("It builds on [the older record](the-older-choice.adr.md).")
    elif how == "code span":
        named = acc._newer("It builds on `docs/adr/the-older-choice.adr.md`.")
    else:
        named = acc._under_title(acc._newer("History."), "Read `docs/adr/the-older-choice.adr.md` first.")
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT}, {NEW: named})
    bad = _bad(found, "ts-dis-adrpair")
    assert [f.status for f in bad] == ["maybe"]
    text = f"{bad[0].place} {bad[0].message} {bad[0].fix}"
    assert OLD in text and NEW in text and "disagree" in text


def test_a_path_from_the_root_and_the_same_path_relative_with_an_anchor_are_one_record(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4
    for n, target in enumerate(["`docs/adr/the-older-choice.adr.md`", "[x](the-older-choice.adr.md#decision)",
                                "[x](docs/adr/the-older-choice.adr.md)"]):
        found = _gate(tmp_path / str(n), {OLD: acc.OLD_TEXT}, {NEW: acc._newer(f"It builds on {target}.")})
        assert [f.status for f in _bad(found, "ts-dis-adrpair")] == ["maybe"], target


@pytest.mark.parametrize("naming", ["the-older-choice.adr.md alone", "The older choice in prose",
                                    "`docs/adr/no-such-record.adr.md`", "[x](no-such-record.adr.md)"])
def test_a_bare_name_a_title_and_a_path_to_nothing_name_no_record(tmp_path: Path, naming: str) -> None:
    # ts-dis-adrpair, AC 4
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT}, {NEW: acc._newer(f"It builds on {naming}.")})
    assert _statuses(found, "ts-dis-adrpair") == ["pass"]


def test_a_record_that_names_itself_is_in_no_pair(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4
    selfish = {NEW: acc._newer("It restates itself, `docs/adr/the-newer-choice.adr.md`.")}
    assert _statuses(_gate(tmp_path / "s", {}, selfish), "ts-dis-adrpair") == ["pass"]


def test_two_records_that_replace_one_record_each_leave_it_in_no_pair(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4
    second = acc._newer("This replaces `docs/adr/the-older-choice.adr.md` whole.").replace("The newer", "The third")
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT}, {NEW: _replacing(), "docs/adr/the-third-choice.adr.md": second})
    paired = [f for f in _bad(found, "ts-dis-adrpair") if OLD in f"{f.place} {f.message}"]
    assert paired == [] and _statuses(found, "ts-dis-adrpair") == ["pass"]


def test_a_pair_with_a_replaced_record_and_a_replaced_record_with_no_pointer_line_draw_no_finding(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT}, {NEW: _replacing("This replaces `docs/adr/the-older-choice.adr.md`.")})
    assert _statuses(found, "ts-dis-adrpair") == ["pass"]


def test_a_pair_finding_fails_no_gate_and_a_workspace_with_no_record_is_n_a(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4
    found = _gate(tmp_path / "a", {OLD: acc.OLD_TEXT}, {NEW: acc._newer("It builds on `docs/adr/the-older-choice.adr.md`.")})
    assert [f.status for f in _bad(found, "ts-dis-adrpair")] == ["maybe"]
    assert not any(f.status == "fail" for f in acc._named(found, "ts-dis-adrpair"))
    none = _gate(tmp_path / "b", {SPEC_A: _spec("Nothing.")}, {})
    for criterion in ("ts-dis-adrpair", "ts-dis-adrunread"):
        gone = acc._named(none, criterion)
        assert [f.status for f in gone] == ["n_a"] and gone[0].message


def test_a_run_whose_only_finding_is_a_pair_passes(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4
    newer = acc._newer("It builds on `docs/adr/the-older-choice.adr.md`.")
    sha = acc._repo(tmp_path, {OLD: acc.OLD_TEXT, NEW: newer})
    acc._write(tmp_path, NEW, acc._under_title(newer, acc.POINTER))  # the one edit an accepted body takes
    ctx = acc.CheckContext(unit="discovery", workdir=tmp_path, request={"task_id": "i1"},
                           artifacts={"discovery": {"handoff": acc.HAND}},
                           git=acc.GitFacts(base=sha, changed_paths=(acc.HAND, NEW)), allow=acc.SPEC.allow_commands,
                           out_dir=tmp_path.parent / f"{tmp_path.name}.out", deadline_at=acc.time.monotonic() + 60)
    result = acc.run_check(acc.SPEC.units["discovery"].gate, ctx)[0]
    findings = list(result.findings)
    assert [f.status for f in _bad(findings, "ts-dis-adrpair")] == ["maybe"]
    assert not [f for f in findings if f.status == "fail"]
    assert result.result in ("PASS", "MAYBE")  # a lead is no failure: the gate's own verdict is never FAIL


# -- which pairs a run reports: those it bears on ---------------------------------------------------------------------

STALE = {f"docs/adr/stale-{n}.adr.md": acc.OLD_TEXT.replace("The older choice", f"Stale {n}") for n in "abcdef"}


def _stale_repo() -> dict[str, str]:
    """Records the run leaves alone: three pairs among them (a-b, c-d, e-f), each with no pointer line back, and
    the older record, which names none and is named by none."""
    files = dict(STALE)
    for one, other in ("ab", "cd", "ef"):
        path = f"docs/adr/stale-{one}.adr.md"
        files[path] = files[path].replace("Some history of the choice, in the older table form.",
                                          f"It builds on `docs/adr/stale-{other}.adr.md`.")
    files[OLD] = acc.OLD_TEXT
    return files


def _pair_of(finding: Any) -> set[str]:
    return {finding.place, finding.message.split("`")[1]}


def test_the_stale_fixture_holds_three_pairs_when_a_run_writes_one_record_of_each(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4: the fixture of the tests below does hold the pairs they say are not reported
    files = _stale_repo()
    wrote = {f"docs/adr/stale-{n}.adr.md": files.pop(f"docs/adr/stale-{n}.adr.md") for n in "ace"}
    bad = _bad(_gate(tmp_path, files, wrote), "ts-dis-adrpair")
    assert sorted(sorted(_pair_of(f)) for f in bad) == [
        [f"docs/adr/stale-{a}.adr.md", f"docs/adr/stale-{b}.adr.md"] for a, b in ("ab", "cd", "ef")]


def test_a_run_reports_the_one_pair_that_holds_its_record_and_none_among_records_it_left_alone(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4, ABH-B18: several stale pairs among untouched records, one pair with the run's record
    found = _gate(tmp_path, _stale_repo(), {NEW: acc._newer("It builds on `docs/adr/the-older-choice.adr.md`.")})
    bad = _bad(found, "ts-dis-adrpair")
    assert [f.status for f in bad] == ["maybe"]
    assert _pair_of(bad[0]) == {OLD, NEW}
    assert "stale-" not in " ".join(_whole(f) for f in acc._named(found, "ts-dis-adrpair"))


def test_a_run_reports_a_pair_whose_untouched_record_names_the_record_it_wrote(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4: the direction of the naming does not matter, the run's record is one of the two
    files = _stale_repo()
    files[OLD] = acc._newer("It builds on `docs/adr/the-newer-choice.adr.md`.").replace("The newer", "The older")
    bad = _bad(_gate(tmp_path, files, {NEW: acc._newer("History.")}), "ts-dis-adrpair")
    assert [_pair_of(f) for f in bad] == [{OLD, NEW}]


@pytest.mark.parametrize("naming", ["`docs/adr/stale-a.adr.md`", "[the record](../adr/stale-b.adr.md)"])
def test_a_run_reports_a_pair_of_which_a_spec_it_wrote_names_one_record(tmp_path: Path, naming: str) -> None:
    # ts-dis-adrpair, AC 4: either record of the pair, as a code span or a link in the changed spec
    found = _gate(tmp_path, _stale_repo(), {SPEC_A: _spec(f"Read {naming} for the reason.")})
    bad = _bad(found, "ts-dis-adrpair")
    assert [_pair_of(f) for f in bad] == [{"docs/adr/stale-a.adr.md", "docs/adr/stale-b.adr.md"}]


def test_a_spec_the_run_left_alone_and_the_runs_own_notes_bring_no_pair_in(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4: a spec of the base that names a record, and a hand-off that names one, are no reason
    files = {**_stale_repo(), SPEC_A: _spec("Read `docs/adr/stale-a.adr.md`.")}
    sha = acc._repo(tmp_path, files)
    hand = tmp_path / acc.HAND
    hand.write_text(hand.read_text(encoding="utf-8") + "\nSee `docs/adr/stale-c.adr.md`.\n", encoding="utf-8")
    found = acc._run(tmp_path, SPEC_B, base=sha)
    pair = acc._named(found, "ts-dis-adrpair")
    assert [f.status for f in pair] == ["n_a"] and "no decision record" in pair[0].message


def test_a_run_that_wrote_no_record_and_named_none_reports_no_pair_and_says_so(tmp_path: Path) -> None:
    # ts-dis-adrpair, AC 4: not applicable, with the reason; a record the check cannot read is still a lead
    found = _gate(tmp_path, _stale_repo(), {SPEC_B: _spec("Changed, and it names no record.")})
    pair = acc._named(found, "ts-dis-adrpair")
    assert [f.status for f in pair] == ["n_a"] and pair[0].message
    assert _statuses(found, "ts-dis-adrunread") == ["pass"]


# -- the not-read check and the cases the criteria name --------------------------------------------------------------


def test_a_record_the_check_cannot_read_is_a_lead_and_in_no_pair(tmp_path: Path) -> None:
    # ts-dis-adrunread, AC 4, AC 5
    sha = acc._repo(tmp_path, {OLD: acc.OLD_TEXT, NEW: acc._newer("It builds on `docs/adr/the-older-choice.adr.md`.")})
    (tmp_path / OLD).write_bytes(b"# Broken \xff\xfe record\n\n\x80 not text\n")
    found = acc._run(tmp_path, OLD, base=sha)
    bad = _bad(found, "ts-dis-adrunread")
    assert [f.status for f in bad] == ["maybe"]
    assert OLD in f"{bad[0].place} {bad[0].message}" and "not read" in bad[0].message
    assert _bad(found, "ts-dis-adrpair") == []


def test_a_workspace_of_readable_records_has_nothing_unread(tmp_path: Path) -> None:
    # ts-dis-adrunread, AC 4
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT, NEW: acc._newer("History.")}, {})
    assert _statuses(found, "ts-dis-adrunread") == ["pass"]


def test_a_context_that_replaces_one_record_and_names_a_second_leaves_the_second_in_a_pair(tmp_path: Path) -> None:
    # AC 5, ts-dis-adrpair, ABH-AC11
    context = ("This replaces [the older record](the-older-choice.adr.md) whole. "
               "It builds on `docs/adr/another-older-choice.adr.md` and keeps it.")
    found = _gate(tmp_path, {OLD: acc.OLD_TEXT, OTHER: acc.OTHER_TEXT}, {NEW: _replacing(context)})
    bad = _bad(found, "ts-dis-adrpair")
    assert [f.status for f in bad] == ["maybe"]
    text = f"{bad[0].place} {bad[0].message} {bad[0].fix}"
    assert OTHER in text and NEW in text and OLD not in text


def test_a_file_that_holds_no_decision_record_gives_no_finding(tmp_path: Path) -> None:
    # ts-dis-adrunread, AC 4
    found = _gate(tmp_path, {SPEC_A: _spec("Read `docs/adr/the-older-choice.adr.md`."), "docs/notes.md": "text\n"}, {})
    for criterion in ("ts-dis-adrpair", "ts-dis-adrunread"):
        assert [f.status for f in acc._named(found, criterion)] == ["n_a"]
