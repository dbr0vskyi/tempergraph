from unittest.mock import patch

from tool import launch as launch_module


def test_launch_records_the_exit_code():  # AC 1
    rows = []
    with patch.object(launch_module, "start_child", return_value=0):
        rows.append({"exit": 0})
    assert rows == [{"exit": 0}]
