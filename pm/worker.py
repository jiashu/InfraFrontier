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


def call(root, *argv, timeout=None):
    cli = [sys.executable, str(Path(__file__).resolve().parents[1]/"infrafrontier"),
           "--root", str(root), "--json"]
    p = subprocess.run(cli + list(argv), capture_output=True, text=True, timeout=timeout)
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


def checkpoint_interval(config):
    seconds = config.get("execution",{}).get("checkpoint_seconds",0)
    require(type(seconds) is int and seconds>=0,"Expected nonnegative checkpoint_seconds")
    return seconds


def run(root, args, selected=None, stop=None, prepared=None):
    root = root.resolve()
    task, worker, *command = args
    require(not (command and selected), "Choose either an executable or --runtime")
    if prepared is not None:
        name = selected
        options,interval,plan_id = prepared
    elif command:
        name, options, interval = "subprocess", {}, 0
    else:
        config = registry.config(root)
        interval = checkpoint_interval(config)
        name, options = registry.resolve(config, selected)
    placement = []
    if name=="ssh":
        node = call(root,"status")["tasks"][task].get("node")
        require(node in options["hosts"],"No SSH host configured for this task")
        placement = [node]
    if prepared is not None:
        placement = [placement[0] if placement else "",plan_id]
    data = call(root, "dispatch", task, worker, *placement)
    lease = data["result"]
    row = data["tasks"][task]
    if not command:
        row["owner_guidance"] = {k:v["note"] for k,v in data["guidance"].items()
                                 if lease["inputs"].get(k)==v["revision"]}
        row["decisions_context"] = {key:data["decisions"][key]["resolution"] for key in row["decisions"]}
        row["dependency_revisions"] = {key:data["tasks"][key]["revision"] for key in row["deps"]}
    ctx = TaskContext(task, row, {k:data["trace"][k] for k in row["requirements"]})
    folder = supervisor.directory(root)
    folder.mkdir(mode=0o700, parents=True, exist_ok=True)
    log = folder / (lease["id"] + ".jsonl")
    log.touch(mode=0o600, exist_ok=False)
    try:
        def save_progress(remaining):
            try:
                info = call(root,"checkpoint",task,lease["id"],"Automatic progress","periodic",timeout=min(remaining,10))["result"]
                if "snapshot" in info:
                    supervisor.record(log,ctx,name,"snapshot",sha256=info["snapshot"]["sha256"])
            except (ValueError,OSError,subprocess.TimeoutExpired):
                supervisor.record(log,ctx,name,"snapshot_failed")
        periodic = (interval,save_progress) if interval and name!="ssh" else None
        result = supervisor.execute(root, ctx, name, options, command, log, stop, periodic)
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


def coordinate(root, mode, allowed=None, expected_id=None, defer=False):
    """Route an explicit subset of managed tasks through the normal dispatch gates."""
    from .engineering import load, coordination_id
    from .model import snapshot
    require(mode in ("plan","run"),"Use coordinate plan or coordinate run")
    config = registry.config(root)
    limits = config.get("execution",{})
    routes = limits.get("routes")
    require(isinstance(routes,dict) and routes,"Configure execution.routes by task ID")
    if allowed is not None:
        require(set(allowed)<=routes.keys(),"Missing approved runtime route for fleet task")
        routes = {k:routes[k] for k in allowed}
    parallel = limits.get("max_parallel_tasks",2)
    budget = limits.get("max_tasks_per_run",parallel)
    require(all(type(n) is int and n>0 for n in (parallel,budget)),"Invalid coordination limits")
    project = root/".project/project.yaml"
    require(not project.parent.is_symlink() and not project.is_symlink(),"Expected local coordinator files")
    initial = load(project)
    require(initial.get("managed") and routes.keys()<=initial["tasks"].keys(),"Unknown or unmanaged route")
    from .performance import attempts,select
    minimum = limits.get("minimum_outcomes",3)
    require(type(minimum) is int and minimum>0,"Invalid minimum_outcomes")
    prepared,choices,selection = {},{},{}
    history = None
    for task,route in routes.items():
        node = initial["tasks"][task].get("node")
        pool = route if isinstance(route,list) else [route]
        require(pool and all(isinstance(n,str) and n for n in pool) and len(set(pool))==len(pool),
                "Specify distinct named runtimes for "+task)
        for name in pool:
            require((name=="ssh")==bool(node),"Runtime placement mismatch for "+task)
            if name not in prepared:
                prepared[name] = registry.resolve(config,name)[1]
            if node:
                require(node in prepared[name]["hosts"],"Missing SSH alias for "+task)
        if len(pool)>1:
            if history is None:
                history = attempts(root,initial)
            choices[task],selection[task] = select(initial,task,pool,prepared,history,minimum,config.get("usd_per_million_tokens"))
        else:
            choices[task] = pool[0]
    routes = choices
    interval = checkpoint_interval(config)

    plan_id = coordination_id(initial)
    require(expected_id is None or expected_id==plan_id,'Fleet inputs changed')

    def current():
        state = load(project)
        require(coordination_id(state)==plan_id,"Project inputs changed. Plan again.")
        return snapshot(state,eligible=routes)

    view = current()
    plan = dict(parallel=parallel,budget=budget,routes=routes,selection=selection,
                next=view["batch"][:min(parallel,budget)],
                states={key:view["tasks"][key]["status"] for key in routes})
    if mode=="plan":
        return plan

    def submit(pool,task,stop):
        name = routes[task]
        return pool.submit(run,root,[task,"agent-"+task],name,stop,(prepared[name],interval,plan_id))

    def execute():
        results = drain(parallel,lambda:current()["batch"],submit,budget)
        final = snapshot(load(project))
        return dict(results=results,routes=routes,selection=selection,failed=any("error" in r for r in results.values()),
                    states={k:final["tasks"][k]["status"] for k in routes if k in final["tasks"]})
    return execute if defer else execute()


def run_ready(root, selected):
    config = registry.config(root)
    name, _ = registry.resolve(config, selected)
    limit = config.get("execution", {}).get("max_parallel_tasks", 2)
    require(type(limit) is int and limit > 0, "Invalid max_parallel_tasks")

    def batch():
        view = call(root, "next", "remote" if name=="ssh" else "local")
        require("trace" in view, "Managed project required")
        return view["batch"]

    return drain(limit,batch,lambda pool,task,stop:pool.submit(run,root,[task,"agent-"+task],name,stop))


def drain(limit,batch,submit,budget=None):
    results = {}
    stop = Event()
    jobs = {}
    halted = False
    with ThreadPoolExecutor(max_workers=limit) as pool:
        try:
            while True:
                busy = set(jobs.values()) | set(results)
                available = limit-len(jobs)
                if budget is not None:
                    available = min(available,budget-len(busy))
                if available and not halted:
                    eligible = [i for i in batch() if i not in busy]
                    for task in eligible[:available]:
                        jobs[submit(pool,task,stop)] = task
                if not jobs:
                    break
                done, _ = wait(jobs,return_when=FIRST_COMPLETED)
                for job in done:
                    task = jobs.pop(job)
                    try:
                        results[task] = job.result()
                    except (ValueError,OSError) as error:
                        if budget is None:
                            raise
                        results[task] = dict(error=str(error))
                    halted |= "status" in results[task] or "error" in results[task]
        except KeyboardInterrupt:
            stop.set()
            raise ValueError("Batch interrupted. Inspect active leases before recovery.") from None
    return results
