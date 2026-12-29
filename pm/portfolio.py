"""Cross-project resource planning on one trusted coordinator."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
import fcntl
import json
import os
from .render import save
from .engineering import coordination_id
from graphlib import TopologicalSorter, CycleError
from pathlib import Path

from .engineering import identifier, load
from .model import require, snapshot, overlap
from .performance import attempts, summary_by_runtime


def projects(path):
    path = Path(path).resolve()
    spec = load(path)
    roots = {identifier(key):(path.parent/value).resolve() for key,value in spec["projects"].items()}
    require(roots and len(set(roots.values()))==len(roots),"Duplicate or empty portfolio")
    capacity = spec["capacity"]
    require("agents" in capacity and all(type(v) is int and v>=0 for v in capacity.values()),
            "Specify shared capacity including agents")
    return spec, roots


def plan(spec,roots):
    free = dict(spec["capacity"])
    states, graph, pool, running = {}, {}, [], []
    history = []
    local_free = {}
    for name,root in roots.items():
        project = load(root/".project/project.yaml")
        require(project.get("managed"),"Managed projects required")
        view = snapshot(project)
        logs = attempts(root,project)
        history.extend(logs)
        local_free[name] = view["free"]
        states[name] = dict(version=view["version"],accepted=view["done"],total=view["total"],
                            blocked=sum(t["status"]=="Blocked" for t in view["tasks"].values()),
                            performance=summary_by_runtime(logs)["overall"])
        for task,row in view["tasks"].items():
            key = name+"/"+task
            graph[key] = [name+"/"+dep for dep in row["deps"]]
            pool.append((key,name,row))
            if row["state"]=="Running":
                running.append(key)
                for unit in free:
                    free[unit] -= row["needs"].get(unit,0)
    rows = {k:t for k,_,t in pool}
    for key,deps in spec.get("requires",{}).items():
        require(key in graph and isinstance(deps,list) and set(deps)<=graph.keys(),"Unknown dependency")
        graph[key].extend(deps)
    try:
        order = list(TopologicalSorter(graph).static_order())
    except CycleError:
        raise ValueError("Portfolio dependency cycle") from None
    satisfied,waiting = set(),{}
    for key in order:
        missing = [dep for dep in graph[key] if dep not in satisfied]
        if missing:
            waiting[key] = missing
        elif rows[key]["status"]=="Done":
            satisfied.add(key)
    def rank(item):
        key,_,t = item
        return t["effective"],t["deadline"],-(t["chain"] or 0),-t["unlocks"],t["waiting"],key
    batch, selected = [],{}
    remaining = dict(free)
    routes = spec.get("routes")
    if routes is not None:
        require(isinstance(routes,list) and routes and len(set(routes))==len(routes)
                and set(routes)<=rows.keys(),"Specify distinct portfolio task IDs")
    for key,name,t in sorted(pool,key=rank):
        if routes is not None and key not in routes:
            continue
        if t["status"]!="Ready" or key in waiting:
            continue
        needs = t["needs"]
        if any(needs.get(unit,0)>n for unit,n in remaining.items()):
            continue
        used = selected.setdefault(name,[])
        if any(overlap(a,b) for a in t["paths"] for b in used):
            continue
        local = local_free[name]
        if any(n>local[unit] for unit,n in needs.items()):
            continue
        used.extend(t["paths"])
        batch.append(key)
        for unit,n in needs.items():
            local[unit]-=n
            if unit in remaining:
                remaining[unit]-=n
    return dict(projects=states,performance=summary_by_runtime(history),running=running,
                waiting=waiting,free=free,after_batch=remaining,batch=batch)


def execute(spec,roots):
    """One batch per invocation. Leases remain authoritative after an interruption."""
    from .worker import coordinate
    require(spec.get("routes"),"Explicit portfolio routes required for execution")
    with ExitStack() as stack:
        for root in sorted(roots.values()):
            directory = root/".project"
            require(not directory.is_symlink(),"Expected local coordinator")
            lock = stack.enter_context(os.fdopen(os.open(directory/".fleet.lock",
                os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600),"r+"))
            fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        def versions():
            return {name:load(root/".project/project.yaml") for name,root in roots.items()}
        before = versions()
        planned = plan(spec,roots)
        groups = {}
        for key in planned["batch"]:
            name,task = key.split("/",1)
            groups.setdefault(name,[]).append(task)
        prepared = {}
        for name,tasks in groups.items():
            prepared[name] = coordinate(roots[name],"run",tasks,coordination_id(before[name]),defer=True)
        require(before==versions(),"Portfolio changed during preflight")
        def launch(name):
            root = roots[name]
            journal = root/".project/artifacts/fleet.json"
            journal.parent.mkdir(mode=0o700,exist_ok=True)
            entry = dict(project=name,version=planned["projects"][name]["version"],
                         tasks=groups[name],state="dispatching")
            save(journal,json.dumps(entry))
            try:
                outcome = prepared[name]()
            except (ValueError,OSError) as exc:
                outcome = dict(failed=True,error=str(exc))
            entry.update(state="inspect" if outcome["failed"] else "returned",
                         attempted=list(outcome.get("results",{})))
            save(journal,json.dumps(entry))
            return outcome
        with ThreadPoolExecutor(max_workers=min(16,max(1,len(groups)))) as pool:
            results = dict(zip(groups,pool.map(launch,groups)))
        return dict(batch=planned["batch"],projects=results,failed=any(v["failed"] for v in results.values()))


def command(args):
    require(len(args)==2 and args[0] in ("plan","run","status"),"Use fleet plan, run or status FILE")
    spec,roots = projects(args[1])
    if args[0]=="run":
        return execute(spec,roots)
    result = plan(spec,roots)
    if args[0]=="status":
        result["journals"] = {name:load(root/".project/artifacts/fleet.json") for name,root in roots.items()
                              if (root/".project/artifacts/fleet.json").is_file()}
    return result
