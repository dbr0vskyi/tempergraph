"""The publish workflow (`.github/workflows/publish-pypi.yml`, publish spec: EPP-B2 to EPP-B6).

No test here runs the workflow on GitHub: these tests read the file as text. The live check is the first engine tag
that the tag job creates after the merge: the publish run starts for the tag, waits for the approval of the
environment `pypi` and uploads. The comments name the criterion of the task (`AC <n>`) and the spec criterion each
test proves.
"""

from __future__ import annotations

from tests.conftest import REPO_ROOT

WORKFLOW = REPO_ROOT / ".github" / "workflows" / "publish-pypi.yml"
TEXT = WORKFLOW.read_text(encoding="utf-8")
LINES = TEXT.splitlines()
UPLOAD = "pypa/gh-action-pypi-publish"


def jobs() -> list[str]:
    return [line.strip()[:-1] for line in LINES[LINES.index("jobs:") + 1:]
            if line.startswith("  ") and not line.startswith("   ") and line.strip().endswith(":")]


def job_block(name: str) -> list[str]:
    """The lines of one job of the workflow, from its key to the next job (read as text)."""
    start = LINES.index(f"  {name}:")
    end = next((i for i in range(start + 1, len(LINES)) if LINES[i].startswith("  ") and not LINES[i].startswith("   ")
                and LINES[i].strip().endswith(":")), len(LINES))
    return LINES[start:end]


def test_the_checkout_of_the_build_job_names_no_fixed_branch_tag_or_commit() -> None:
    # EPP-AC2, AC 5
    build = job_block("build")
    assert any("actions/checkout@" in line for line in build)
    assert not [line for line in LINES if line.strip().startswith(("ref:", "- ref:"))]


def test_the_manual_trigger_stays() -> None:
    # EPP-AC3, AC 5
    start = LINES.index("on:")
    on_block = LINES[start + 1:next(i for i in range(start + 1, len(LINES)) if not LINES[i].startswith(" "))]
    assert "  workflow_dispatch:" in on_block


def test_the_one_upload_job_runs_in_the_environment_pypi_and_no_other_job_uploads() -> None:
    # EPP-AC4, AC 5
    uploading = [name for name in jobs() if any(UPLOAD in line for line in job_block(name))]
    assert uploading == ["publish"]
    publish = job_block("publish")
    start = publish.index("    environment:")
    assert "      name: pypi" in publish[start + 1:start + 3]
    assert not any(line.startswith("    environment:") for line in job_block("build"))
    assert TEXT.count(UPLOAD) == 1


def test_only_the_upload_job_may_request_an_identity_token_and_the_default_is_read() -> None:
    # EPP-AC5, AC 5
    assert "\npermissions:\n  contents: read\n" in TEXT
    assert TEXT.count("id-token: write") == 1
    assert "      id-token: write" in job_block("publish")
    assert not any("id-token" in line for line in job_block("build"))


def test_a_version_pypi_holds_is_checked_before_the_upload_job_and_skips_it() -> None:
    # EPP-AC6, AC 5
    build = job_block("build")
    assert "    outputs:" in build
    assert "      held: ${{ steps.index.outputs.held }}" in build
    text = "\n".join(build)
    assert "id: index" in text
    assert "https://pypi.org/pypi/tempergraph/" in text
    assert "pyproject.toml" in text
    assert "    if: needs.build.outputs.held != 'true'" in job_block("publish")
    assert "skip-existing" not in TEXT
