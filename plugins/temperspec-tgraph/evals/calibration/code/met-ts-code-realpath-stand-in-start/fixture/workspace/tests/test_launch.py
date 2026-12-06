from tool.launch import launch


def test_launch_records_the_exit_code():  # AC 1
    rows = []
    assert launch(["git", "--version"], rows) == 0
    assert rows == [{"exit": 0}]
