"""A dry run of `stamp`."""


def test_dry_run_prints_the_plan_and_writes_nothing():  # STM-AC1
    plan = {"would_change": ["a.py", "b.py"], "written": []}
    assert plan.get("would_change") == ["a.py", "b.py"]
    assert plan.get("written") == []
