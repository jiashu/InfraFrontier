"""Offline scope proposals and explicit transfer of a single reviewed guidance note."""
from copy import deepcopy
from graphlib import TopologicalSorter, CycleError
import json
from pathlib import Path, PurePosixPath
from .engineering import digest, identifier
from .model import overlap, require


def decompose(baseline, task_id):
    """Split distinct declared scopes while retaining all downstream dependency gates."""
    result = deepcopy(baseline)
    tasks = result["tasks"]
    parent = tasks[identifier(task_id)]
    paths = parent["paths"]
    require(isinstance(paths,list) and len(paths)>1,"Provide multiple independent write paths")
    for i,path in enumerate(paths):
        require(isinstance(path,str) and path.strip() and PurePosixPath(path).parts
                and not path.startswith("/") and ".." not in PurePosixPath(path).parts,
                "Invalid write path")
        require(not any(overlap(path,other) for other in paths[:i]),"Overlapping write scopes")
    children = [f"{task_id}-{n+1:02}" for n in range(len(paths))]
    require(not set(children).intersection(tasks),"Generated task ID already exists")
    hours = parent.get("hours")
    require(hours is None or type(hours) is int and hours>=len(paths),"Allocate at least one hour per child")
    for task in tasks.values():
        require(isinstance(task.get("deps",[]),list) and set(task.get("deps",[]))<=tasks.keys(),
                "Unknown prerequisite")
    del tasks[task_id]
    for n,(key,path) in enumerate(zip(children,paths)):
        child = deepcopy(parent)
        child.update(paths=[path],title=f"{parent['title']} ({path})")
        if hours is not None:
            child["hours"] = hours//len(paths)+int(n<hours%len(paths))
        tasks[key] = child
    for task in tasks.values():
        if task_id in task.get("deps",[]):
            task["deps"] = [key for dep in task["deps"] for key in (children if dep==task_id else [dep])]
    try:
        list(TopologicalSorter({key:t.get("deps",[]) for key,t in tasks.items()}).static_order())
    except CycleError:
        raise ValueError("Dependency cycle in proposed baseline") from None
    return result


def fingerprint(value):
    return digest(json.dumps(value,sort_keys=True,separators=(",",":"),allow_nan=False).encode())


def contract(rule):
    # Allow different project-local owners, source references and requirement numbers.
    return fingerprint({k:v for k,v in rule.items() if k not in ("owner","source","revision")})


def export_note(project,req):
    rule = project["requirements"][req]
    info = project.get("guidance",{}).get(req)
    require(info and info["revision"]==rule["revision"],"No current guidance")
    payload = dict(version=1,source_requirement=req,source_revision=info["revision"],
                   contract=contract(rule),note=info["note"])
    return dict(payload=payload,sha256=fingerprint(payload))


def import_note(rule,path,approved):
    with Path(path).open("rb") as stream:
        raw = stream.read(32769)
    require(len(raw)<=32768,"Oversized guidance bundle")
    bundle = json.loads(raw)
    data = bundle["payload"]
    require(fingerprint(data)==approved==bundle["sha256"],"Guidance digest mismatch")
    require(set(data)=={"version","source_requirement","source_revision","contract","note"}
            and data["version"]==1 and type(data["source_revision"]) is int and data["source_revision"]>0
            and isinstance(data["note"],str),"Invalid guidance payload")
    require(data["contract"]==contract(rule),"Different requirement contract")
    return data["note"],dict(requirement=identifier(data["source_requirement"]),
                             revision=data["source_revision"],sha256=approved)
