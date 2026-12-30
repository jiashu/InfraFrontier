"""Derive the entire execution view from one validated project snapshot."""
from datetime import date, datetime, timezone
from graphlib import TopologicalSorter, CycleError
from pathlib import PurePosixPath
import re

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def require(ok, message):
    if not ok:
        raise ValueError(message)

def overlap(a, b):
    a, b = PurePosixPath(a), PurePosixPath(b)
    return a == b or a in b.parents or b in a.parents

def validate(p):
    tasks, milestones = p["tasks"], p["milestones"]
    for table in (tasks, milestones, p["decisions"]):
        for key in table:
            require(re.fullmatch(r"[\w.-]+", key), f"Invalid ID {key}")
    for m in milestones.values():
        date.fromisoformat(m["due"])
        require(m["goal"] and m["criteria"], "Missing milestone outcome")
    for n in p["capacity"].values():
        require(type(n) is int and n >= 0, "Invalid capacity")
    for i, t in tasks.items():
        for field in ("deps","decisions","checks","paths","subtasks"):
            require(isinstance(t[field],list) and all(isinstance(x,str) and x.strip() for x in t[field]),f"{i}: invalid {field}")
        require(type(t["high"]) is bool and isinstance(t["needs"],dict),f"{i}: invalid risk or resources")
        require(t["needs"].get("agents",0)>0,f"{i}: allocate at least one agent")
        require(t["milestone"] in milestones, f"{i}: unknown milestone")
        require(t["priority"] in ("P0","P1","P2","P3"), f"{i}: invalid priority")
        require(t["state"] in ("Backlog","Running","Paused","Verification","Review","Done","Cancelled"), f"{i}: invalid state")
        require(set(t["deps"]) <= tasks.keys(), f"{i}: missing dependency")
        require(set(t["decisions"]) <= p["decisions"].keys(), f"{i}: missing decision")
        require(t["checks"] and t["owner"] and t["title"], f"{i}: missing task fields")
        require(t["hours"] is None or type(t["hours"]) is int and t["hours"] > 0, f"{i}: invalid hours")
        for k,n in t["needs"].items():
            require(k in p["capacity"] and type(n) is int and n > 0, f"{i}: invalid resource {k}")
        for path in t["paths"]:
            require(path and not path.startswith("/") and ".." not in PurePosixPath(path).parts, f"{i}: invalid path")
        if t["state"] in ("Review","Done"):
            require(set(t["checks"]) <= t["evidence"].keys() and t["revision"], f"{i}: missing evidence")
        if t["state"] == "Done":
            require(t["reviewer"] and t["reviewer"] != t["owner"] and (not t["high"] or t["approved"]), f"{i}: missing approval")
    try:
        return list(TopologicalSorter({i:t["deps"] for i,t in tasks.items()}).static_order())
    except CycleError as exc:
        raise ValueError(f"Dependency cycle {exc.args[1]}") from exc

def snapshot(p, remote=None, eligible=None):
    order = validate(p)
    tasks, ms = p["tasks"], p["milestones"]
    remaining = dict(p["capacity"])
    active = {}
    children = {i:[] for i in tasks}
    rows = {}
    for i in order:
        t = tasks[i]
        reasons = [t["block"]] if t["block"] else []
        for d in t["deps"]:
            if t["state"] != "Cancelled":
                children[d].append(i)
            if rows[d]["status"] != "Done":
                reasons.append("Requires " + d)
        reasons += ["Decision " + d for d in t["decisions"] if not p["decisions"][d]["resolution"]]
        committed = ms[t["milestone"]]["committed"]
        if not committed:
            reasons.append("Uncommitted milestone")
        state = t["state"]
        if state == "Cancelled":
            reasons = []
        if state in ("Running","Verification","Review","Done"):
            require(not reasons, f"{i}: active or completed with unmet gates")
        if state=="Review" and not t["reviewer"]:
            remaining["reviewers"]-=1
            require(remaining["reviewers"]>=0,"Reviewer capacity full. Finish pending reviews first")
        if state == "Running":
            for k,n in t["needs"].items():
                remaining[k] -= n
                require(remaining[k] >= 0, f"Over capacity: {k}")
            active[i] = t
        rows[i] = dict(t, id=i, reasons=reasons, status=state,
                       effective=t["priority"], deadline=ms[t["milestone"]]["due"])
    def conflicts(t, running, free):
        why = ["Capacity " + k for k,n in t["needs"].items() if n > free[k]]
        for j,r in running.items():
            if any(overlap(a,b) for a in t["paths"] for b in r["paths"]):
                why.append("Write conflict " + j)
        return why
    descendants = {}
    for i in reversed(order):
        r = rows[i]
        if i in active:
            require(not conflicts(r,{j:v for j,v in active.items() if j!=i},p["capacity"]), f"{i}: conflicting allocation")
        successors = [j for j in children[i] if ms[rows[j]["milestone"]]["committed"] and rows[j]["status"] != "Done"]
        descendants[i] = set(successors)
        for j in successors:
            descendants[i].update(descendants[j])
            r["effective"] = min(r["effective"],rows[j]["effective"])
            r["deadline"] = min(r["deadline"],rows[j]["deadline"])
        r["unlocks"] = len(descendants[i])
        lengths = [rows[j]["chain"] for j in successors]
        r["chain"] = None if None in lengths or not r["hours"] else r["hours"] + max(lengths,default=0)
    # Classify in prerequisite order so routine waits stay in the backlog.
    for i in order:
        r=rows[i]
        if r["state"]!="Backlog" or not ms[r["milestone"]]["committed"]:
            continue
        if not r["reasons"]:
            r["reasons"] += conflicts(r,active,remaining)
            r["status"]="Blocked" if r["reasons"] else "Ready"
        elif r["block"] or any(not p["decisions"][d]["resolution"] for d in r["decisions"]) or any(
            rows[d]["status"] in ("Cancelled","Blocked","Paused") or not ms[rows[d]["milestone"]]["committed"]
            for d in r["deps"]
        ):
            r["status"]="Blocked"
    for i,r in rows.items():
        if r["state"]=="Running" and r.get("lease") and datetime.fromisoformat(r["lease"]["expires"])<=datetime.now(timezone.utc):
            r["reasons"].append("Lease expired. Inspect and recover.")
            r["status"]="Blocked"
    if "lifecycle" in p and "planning" not in p["lifecycle"]["completed"]:
        for row in rows.values():
            if row["status"]=="Ready":
                row["status"]="Blocked"
                row["reasons"].append("Awaiting lifecycle planning")
    for key,ids in p.get("artifact_holds",{}).items():
        for i in ids:
            rows[i]["reasons"].append("Revising "+key)
            rows[i]["status"]="Blocked"
    for key,cr in p.get("changes",{}).items():
        if cr["state"]=="pending":
            for i in cr["affected"]:
                rows[i]["reasons"].append("Change "+key)
                rows[i]["status"]="Blocked"
    for i,r in rows.items():
        if r.get("attempt",0) and r["status"]=="Ready" and r["attempt"]>=r["budget"]["attempts"]:
            r["status"]="Blocked"
            r["reasons"].append("Attempt budget exhausted")
        if r.get("autonomy")=="L0" and r["status"]=="Ready":
            r["status"]="Blocked"
            r["reasons"].append("Inspection only")
    queue = sorted((i for i in order if rows[i]["status"]=="Ready"),
        key=lambda i:(rows[i]["effective"],rows[i]["deadline"],-(rows[i]["chain"] or 0),
                      -rows[i]["unlocks"],rows[i]["waiting"],i))
    free, running, batch = remaining.copy(), active.copy(), []
    for i in queue:
        if eligible is not None and i not in eligible:
            continue
        r = rows[i]
        if remote is not None and ("node" in r)!=remote:
            continue
        if not conflicts(r,running,free):
            batch.append(i)
            running[i] = r
            for k,n in r["needs"].items():
                free[k] -= n
    committed = [r for r in rows.values() if ms[r["milestone"]]["committed"]]
    done = [r for r in committed if r["status"]=="Done"]
    effort = None
    if committed and all(r["hours"] for r in committed):
        effort = [sum(r["hours"] for r in done),sum(r["hours"] for r in committed)]
    roadmap = {}
    for key,m in ms.items():
        group = [r for r in rows.values() if r["milestone"]==key]
        pending = [r for r in group if r["status"] not in ("Done","Cancelled")]
        paths = {}
        for r in pending:
            prev = [paths[d] for d in r["deps"] if d in paths]
            h,ids = max(prev,default=(0,[]))
            paths[r["id"]] = (h+(r["hours"] or 0),ids+[r["id"]])
        hours,path = max(paths.values(),default=(0,[]))
        known = all(r["hours"] for r in pending)
        accepted = sum(r["status"]=="Done" for r in group)
        health = "Backlog" if not m["committed"] else "Complete" if group and accepted==len(group) else (
            "At risk" if any(r["status"] in ("Blocked","Cancelled","Paused") for r in group)
            or date.fromisoformat(m["due"]) < date.today() else "Open")
        roadmap[key] = dict(m,health=health,done=accepted,total=len(group),
                            hours=hours if known else None,path=path if known else [])
    iteration=dict(p.get("iteration",dict(id="Unplanned",tasks=[],hours=0)))
    planned=[rows[j] for j in iteration["tasks"]]
    iteration["done"]=sum(r["status"]=="Done" for r in planned)
    iteration["planned"]=sum(r["hours"] or 0 for r in planned) if all(r["hours"] for r in planned) else None
    iteration["attention"]=[r["id"] for r in planned if r["status"] in ("Cancelled","Blocked","Paused")]
    return dict(source='in-memory',iteration=iteration,name=p["name"], version=len(p["events"]), generated=now(),tasks=rows,
                milestones=roadmap,decisions=p["decisions"],events=p["events"],capacity=p["capacity"],
                free=remaining,queue=queue,batch=batch,done=len(done),total=len(committed),effort=effort,
                baseline=p["baseline"],risks=p["risks"])
