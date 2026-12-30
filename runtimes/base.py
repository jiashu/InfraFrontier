"""The coordinator owns leases. Adapters only produce edits and execution records."""
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
import json
import os
import signal
import subprocess


@dataclass(frozen=True)
class TaskContext:
    task_id: str
    task: dict
    requirements: dict

    @property
    def workspace(self):
        return Path(self.task["lease"]["path"]).resolve()

    def prompt(self):
        skills = self.workspace / ".agents/skills"
        guidance = []
        for path in [self.workspace / "AGENTS.md", skills / "implement-task/SKILL.md"]:
            if path.is_file() and path.resolve().is_relative_to(self.workspace):
                guidance.append(path.read_text()[:4000])
        fields = ("title", "component", "paths", "checks", "risk", "budget",
                  "decisions_context", "dependency_revisions", "subtasks", "owner_guidance", "design")
        assignment = {k: self.task.get(k) for k in fields}
        assignment.update(id=self.task_id, requirements=self.requirements)
        if self.task.get("handoff"):
            info = self.task["handoff"]
            assignment["reviewed_handoff"] = dict(note=info["note"], restored_paths=info["paths"],
                                                   prior_attempt=info["attempt"])
        return ("Implement the task in the current workspace. Only edit the allowed paths. "
                "Leave edits uncommitted for the coordinator. Do not change Git metadata, "
                "review records or policy. Report blockers instead of bypassing permissions.\n"
                + json.dumps(assignment, ensure_ascii=False) + "\n" + "\n".join(guidance))


@dataclass
class RuntimeResult:
    outcome: str
    reason: str = ""
    session: str = ""
    usage: dict = field(default_factory=dict)


@dataclass
class RuntimeEvent:
    lease: str
    task: str
    runtime: str
    event: str
    details: dict
    at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class Adapter:
    capabilities = ("local", "edits")

    def preflight(self, options):
        pass

    def execute(self, context, options, emit):
        raise NotImplementedError

    @staticmethod
    def cancel(process):
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except ProcessLookupError:
            pass
        process.wait()

    @staticmethod
    def inspect(path):
        # Interrupted appends can leave a partial final line, even midway through UTF-8.
        with path.open("rb") as stream:
            return [json.loads(line) for line in stream if line.endswith(b"\n")]


class Subprocess(Adapter):
    capabilities = ("local", "explicit-command")

    def execute(self, context, options, emit):
        env = options["env"].copy()
        env["INFRAFRONTIER_TASK"] = json.dumps(dict(task=context.task, requirements=context.requirements))
        return subprocess.Popen(options["command"], cwd=context.workspace, env=env,
                                start_new_session=True, stdout=options["log"], stderr=subprocess.STDOUT)
