"""Where the state of each job is kept."""

import json


class Store:
    def __init__(self, folder):
        self.folder = folder

    def _file(self, job):
        return self.folder / f"{job}.json"

    def state(self, job):
        return json.loads(self._file(job).read_text())["state"]

    def set_state(self, job, state):
        self._file(job).write_text(json.dumps({"state": state}))

    def mark_resumed(self, job):
        if self.state(job) != "paused":
            raise ValueError("not paused")
        self.set_state(job, "running")
