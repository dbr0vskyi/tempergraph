"""The tag job of the CI workflow (`.github/workflows/ci.yml`, version-tags spec: VTG-B16 to VTG-B25).

No test here runs the workflow file on GitHub: these tests read it as text. The live check is the first push to
`main` after the merge that raises a plugin version: the job `tags` creates the tag, and a re-run of the job creates
nothing. The operator records the result on issue #276.

The comments name the criterion of the task (`AC <n>`) and the spec criterion each test proves.
"""

from __future__ import annotations

import re
from pathlib import Path

from tests.conftest import REPO_ROOT

WORKFLOW = REPO_ROOT / ".github" / "workflows" / "ci.yml"
TEXT = WORKFLOW.read_text(encoding="utf-8")
LINES = TEXT.splitlines()
TAGS_IF = "    if: github.event_name == 'push' && github.ref == 'refs/heads/main'"


def job_block(name: str) -> list[str]:
    """The lines of one job of the CI workflow, from its key to the next job (read as text)."""
    start = LINES.index(f"  {name}:")
    end = next((i for i in range(start + 1, len(LINES)) if LINES[i].startswith("  ") and not LINES[i].startswith("   ")
                and LINES[i].strip().endswith(":")), len(LINES))
    return LINES[start:end]


def jobs() -> list[str]:
    return [line.strip()[:-1] for line in LINES[LINES.index("jobs:") + 1:]
            if line.startswith("  ") and not line.startswith("   ") and line.strip().endswith(":")]


# -- VTG-AC13: where the job runs ------------------------------------------------------------------------------


def test_the_tag_job_runs_for_a_push_to_main_after_the_version_check() -> None:
    # VTG-AC13, AC 8
    block = job_block("tags")
    assert [line for line in block if line.startswith("    if:")] == [TAGS_IF]
    assert "    needs: versions" in block


def test_no_pull_request_path_reaches_the_tag_job() -> None:
    # VTG-AC13, AC 8
    assert "pull_request" not in "\n".join(job_block("tags"))
    assert "pull_request_target" not in TEXT
    for other in jobs():
        if other != "tags":
            assert not any(line.strip().startswith("needs:") and "tags" in line for line in job_block(other)), other


# -- VTG-AC14: what the job runs -------------------------------------------------------------------------------


def test_the_tag_job_checks_out_the_pushed_commit_with_its_history_and_runs_the_script() -> None:
    # VTG-AC14, AC 8
    block = "\n".join(job_block("tags"))
    assert "ref: ${{ github.sha }}" in block
    assert "fetch-depth: 0" in block
    assert 'git config --global user.name "' in block and 'git config --global user.email "' in block
    assert 'python .github/tag-versions.py --head "$GITHUB_SHA" --remote origin' in block


# -- VTG-AC15, VTG-AC16: permissions and secrets ---------------------------------------------------------------


def test_only_the_tag_job_may_write_and_the_default_is_read() -> None:
    # VTG-AC15, AC 9
    assert "\npermissions:\n  contents: read\n" in TEXT
    assert TEXT.count("contents: write") == 1
    assert "contents: write" in "\n".join(job_block("tags"))
    for name in jobs():
        has_key = any(line.startswith("    permissions:") for line in job_block(name))
        assert has_key == (name == "tags"), name


def test_the_tag_job_pushes_with_the_built_in_token_and_no_other_secret_is_named() -> None:
    # VTG-AC16, AC 9
    assert set(re.findall(r"secrets\.(\w+)", TEXT)) <= {"GITHUB_TOKEN"}
    assert "persist-credentials" not in "\n".join(job_block("tags"))


# -- VTG-AC17, VTG-AC18: concurrency ---------------------------------------------------------------------------


def test_pushes_to_main_are_not_cancelled_and_other_refs_are() -> None:
    # VTG-AC17, AC 10
    assert ("\nconcurrency:\n  group: ci-${{ github.ref }}\n"
            "  cancel-in-progress: ${{ github.ref != 'refs/heads/main' }}\n") in TEXT


def test_the_tag_job_has_a_concurrency_group_of_its_own_that_never_cancels() -> None:
    # VTG-AC18, AC 10
    block = job_block("tags")
    start = block.index("    concurrency:")
    group = next(line for line in block[start + 1:] if line.strip().startswith("group:"))
    assert not group.split(":", 1)[1].strip().startswith("ci-")
    assert "      cancel-in-progress: false" in block[start + 1:start + 3]


# -- AC 11, AC 12: the spec and the contributing guide ---------------------------------------------------------

SPECS = REPO_ROOT / "plugins" / "tempergraph" / "docs" / "specs"
TESTS = Path(__file__).parent
DRY_RUN = "python .github/tag-versions.py --head HEAD --remote origin --dry-run"


def test_the_spec_is_linked_owned_within_budget_and_every_criterion_has_a_test() -> None:
    # AC 11
    spec = (SPECS / "version-tags.spec.md").read_text(encoding="utf-8")
    assert "version-tags.spec.md" in (SPECS / "overview.spec.md").read_text(encoding="utf-8")
    metadata = (SPECS / "version-metadata.spec.md").read_text(encoding="utf-8")
    owned = metadata[metadata.index("## Does not own"):]
    owned = owned[:owned.index("\n## ", 1)]
    assert "`version-tags.spec.md`" in owned
    assert len(spec.splitlines()) <= 400 and len(spec.encode("utf-8")) <= 30_720
    tests = "".join((TESTS / name).read_text(encoding="utf-8")
                    for name in ("test_repository_tags.py", "test_ci_tags_job.py"))
    for number in range(1, 19):
        assert re.search(rf"VTG-AC{number}\b", tests), number


def test_contributing_states_the_tag_in_its_versions_section() -> None:
    # AC 12
    text = (REPO_ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    versions = text[text.index("\n## Versions"):]
    start = versions.index("### Version tags")
    section = versions[start:]
    section = section[:section.index("\n### ", 1)] if "\n### " in section[1:] else section
    flat = " ".join(section.split())
    assert "<plugin>--v<version>" in flat
    assert "push to `main`" in flat and "version check" in flat
    assert "never moved" in flat
    assert DRY_RUN in flat


# -- AC 13: the live check -------------------------------------------------------------------------------------


def test_this_module_says_that_no_test_runs_the_workflow_and_names_the_live_check() -> None:
    # AC 13
    doc = Path(__file__).read_text(encoding="utf-8").split('"""')[1]
    flat = " ".join(doc.split())
    assert "No test here runs the workflow file on GitHub" in flat
    assert "first push to `main` after the merge that raises a plugin version" in flat
    assert "#276" in flat
