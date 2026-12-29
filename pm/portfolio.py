"""Cross-project resource planning on one trusted coordinator."""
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
    for key,name,t in sorted(pool,key=rank):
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


def command(args):
    require(len(args)==2 and args[0]=="plan","Use fleet plan FILE")
    return plan(*projects(args[1]))
