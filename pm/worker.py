"""Run a worker outside the project lock and submit through the normal managed gates."""
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import asdict
import json
from pathlib import Path
from threading import Event
import subprocess
import sys
from .model import require
from runtimes import registry, supervisor
from runtimes.base import TaskContext


def call(root, *argv):
    cli = [sys.executable, str(Path(__file__).resolve().parents[1]/"infrafrontier"),
           "--root", str(root), "--json"]
    p = subprocess.run(cli + list(argv), capture_output=True, text=True)
    require(p.returncode == 0, p.stderr.strip())
    return json.loads(p.stdout)


def runtime(root, args):
    if len(args)==2 and args[0]=="gpu-inventory":
        from pm.engineering import load
        from runtimes.remote import probe
        node = args[1]
        expected = load(root/".project/project.yaml").get("nodes",{}).get(node)
        require(expected and expected.get("devices"),"Select a baseline node with GPUs")
        _,options = registry.resolve(registry.config(root),"ssh")
        return probe(options["hosts"][node],node,expected)
    if args == ["list"]:
        return {name:list(adapter.capabilities) for name,adapter in registry.ADAPTERS.items()}
    if len(args) == 2 and args[0] == "doctor":
        registry.resolve(registry.config(root), args[1])
        return dict(runtime=args[1], preflight="passed")
    if len(args) == 2 and args[0] == "diagnose":
        from runtimes.diagnostics import diagnose
        return diagnose(root,args[1],call(root,"status"))
    if len(args) == 2 and args[0] == "inspect":
        return dict(task=args[1], attempts=supervisor.inspect(root, args[1]))
    if len(args)==2 and args[0]=="history":
        view = call(root,"status")
        task = view["tasks"][args[1]]
        actions = {"dispatch","checkpoint","recover","handoff","discard-handoff","reject",
                   "submit","invalidate","resume","review","approve"}
        events = view["events"]
        current = max((i+1 for i,e in enumerate(events) if e["action"]=="cycle"), default=0)
        history = [event for event in events[current:]
                   if event.get("id")==args[1] and event["action"] in actions]
        return dict(task=args[1], attempts=task.get("attempt",0),
                    pending=task.get("pending_handoff"), events=history)
    raise ValueError("Use runtime list, doctor NAME, gpu-inventory NODE, inspect TASK, history TASK or diagnose TASK")


def run(root, args, selected=None, stop=None):
    root = root.resolve()
    task, worker, *command = args
    require(not (command and selected), "Choose either an executable or --runtime")
    if command:
        name, options = "subprocess", {}
    else:
        name, options = registry.resolve(registry.config(root), selected)
    placement = []
    if name=="ssh":
        node = call(root,"status")["tasks"][task].get("node")
        require(node in options["hosts"],"No SSH host configured for this task")
        placement = [node]
    data = call(root, "dispatch", task, worker, *placement)
    lease = data["result"]
    row = data["tasks"][task]
    if not command:
        row["decisions_context"] = {key:data["decisions"][key]["resolution"] for key in row["decisions"]}
        row["dependency_revisions"] = {key:data["tasks"][key]["revision"] for key in row["deps"]}
    ctx = TaskContext(task, row, {k:data["trace"][k] for k in row["requirements"]})
    folder = supervisor.directory(root)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    log = folder / (lease["id"] + ".jsonl")
    log.touch(mode=0o600, exist_ok=False)
    try:
        result = supervisor.execute(root, ctx, name, options, command, log, stop)
        supervisor.record(log, ctx, name, "execution", **asdict(result))
        require(result.outcome == "completed", f"{name} {result.outcome} {result.reason}")
        note = "Worker finished. Log " + ("worker-"+lease["id"]+".log" if command else log.name)
        call(root, "checkpoint", task, lease["id"], note)
        if row["effective_autonomy"] == "L1":
            candidate = dict(worktree=str(ctx.workspace), lease=lease["id"], status="owner handoff")
        else:
            extra = [] if command else ["commit-scoped"]
            candidate = call(root, "finish", task, lease["id"], *extra)["result"]
        supervisor.record(log, ctx, name, "handoff", **candidate)
        return candidate
    except (OSError, ValueError, TypeError) as error:
        supervisor.record(log, ctx, name, "stopped")
        raise ValueError(f"{error}. Inspect {log} and task {task} before recovery") from error


def run_ready(root, selected):
    config = registry.config(root)
    name, _ = registry.resolve(config, selected)
    limit = config.get("execution", {}).get("max_parallel_tasks", 2)
    require(type(limit) is int and limit > 0, "Invalid max_parallel_tasks")
    results = {}
    stop = Event()
    jobs = {}
    with ThreadPoolExecutor(max_workers=limit) as pool:
        try:
            while True:
                view = call(root, "next", "remote" if name=="ssh" else "local")
                require("trace" in view, "Managed project required")
                # A submitted future may not have acquired its lease yet.
                busy = set(jobs.values()) | set(results)
                eligible = [i for i in view["batch"] if i not in busy]
                for task in eligible[:limit-len(jobs)]:
                    job = pool.submit(run,root,[task,"agent-"+task],name,stop)
                    jobs[job] = task
                if not jobs:
                    break
                done, _ = wait(jobs,return_when=FIRST_COMPLETED)
                for job in done:
                    results[jobs.pop(job)] = job.result()
                if any("status" in result for result in results.values()):
                    for job,task in jobs.items():
                        results[task] = job.result()
                    break
        except KeyboardInterrupt:
            stop.set()
            raise ValueError("Batch interrupted. Inspect active leases before recovery.") from None
    return results
