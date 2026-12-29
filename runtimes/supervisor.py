"""One bounded process group per lease. No coordinator locks across model calls."""
from dataclasses import asdict
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import subprocess
import sys
from .base import RuntimeEvent, RuntimeResult
from .registry import ADAPTERS


def directory(root):
    return root / ".project/artifacts/runtimes"


def inspect(root, task):
    attempts = []
    for log in sorted(directory(root).glob("*.jsonl"), key=lambda p: p.stat().st_mtime):
        events = ADAPTERS["subprocess"].inspect(log)
        if events and events[0]["task"] == task:
            attempts.append(events)
    return attempts


def record(log, ctx, name, event, **details):
    item = RuntimeEvent(ctx.task["lease"]["id"], ctx.task_id, name, event, details)
    with log.open("a") as stream:
        print(json.dumps(asdict(item)), file=stream)


def execute(root, ctx, name, options, command, log, stop=None):
    adapter = ADAPTERS[name]
    lease = ctx.task["lease"]
    env = {k:v for k,v in os.environ.items() if k in ("PATH","HOME","LANG","TMPDIR","VIRTUAL_ENV")}
    end = datetime.fromisoformat(lease["expires"])
    record(log, ctx, name, "started", input_commit=lease["input_commit"], model=options.get("model"))
    if command:
        out = root / ".project" / ("worker-" + lease["id"] + ".log")
        with out.open("xb") as stream:
            proc = adapter.execute(ctx, dict(command=command, env=env, log=stream), None)
        payload = None
    else:
        payload = json.dumps([name, asdict(ctx), options, str(log)]).encode()
        proc = subprocess.Popen([sys.executable, "-m", "runtimes.child"],
                                cwd=Path(__file__).resolve().parents[1], env=env,
                                start_new_session=True, stdin=subprocess.PIPE,
                                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        while True:
            seconds = (end - datetime.now(timezone.utc)).total_seconds()
            if seconds <= 0 or (stop and stop.is_set()):
                adapter.cancel(proc)
                return RuntimeResult("interrupted", "timeout or interrupt")
            try:
                output, _ = proc.communicate(payload, timeout=min(seconds, 0.5) if stop else seconds)
                break
            except subprocess.TimeoutExpired:
                # communicate resumes any partial pipe write on the next call.
                payload = None
    except KeyboardInterrupt:
        adapter.cancel(proc)
        return RuntimeResult("interrupted", "keyboard interrupt")
    except BaseException:
        adapter.cancel(proc)
        raise
    if proc.returncode:
        return RuntimeResult("failed", f"worker exit {proc.returncode}")
    if command:
        return RuntimeResult("completed")
    return RuntimeResult(**json.loads(output))
