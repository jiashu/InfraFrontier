from .model import now, require, snapshot, validate

def task(title, milestone, owner, priority="P1", **kw):
    return dict(dict(title=title,milestone=milestone,owner=owner,priority=priority,
        epic="General",feature=title,phase="Implementation",component="runtime",
        deps=[],decisions=[],checks=["test"],needs={"agents":1},paths=[],hours=None,
        high=False,state="Backlog",block="",waiting=now(),revision="",evidence={},
        reviewer="",approved=False,subtasks=[],started=""),**kw)

def reset(p, seeds, reason):
    affected = set(seeds)
    for i in validate(p):
        t = p["tasks"][i]
        if t["state"]=="Cancelled":
            continue
        if i in affected or affected.intersection(t["deps"]):
            affected.add(i)
            if t["state"]!="Backlog" or t["evidence"]:
                p["events"].append(dict(at=now(),action="invalidate",id=i,detail=reason,
                                        previous=t["revision"],evidence=t["evidence"]))
            for field in ("diff","attestation","checkpoint","lease","worker"):
                t.pop(field,None)
            t.update(state="Backlog",revision="",evidence={},reviewer="",approved=False,
                     waiting=now(),started="")
    return sorted(affected)

def apply(p, action, i, value, owner):
    tasks = p["tasks"]
    rows = snapshot(p)["tasks"]
    if action in ("iteration","milestone","commit","add","priority","cancel","decision","resolve",
                  "reopen","capacity","approve","risk","reschedule","revise"):
        require(owner,"Owner key required")
    if action=="iteration":
        ids=value["tasks"]
        require(len(set(ids))==len(ids) and set(ids)<=tasks.keys(),"Unknown or duplicate task")
        require(all(p["milestones"][tasks[j]["milestone"]]["committed"] and tasks[j]["state"]!="Cancelled" for j in ids),"Iteration requires committed work")
        require(all(tasks[j]["hours"] for j in ids),"Estimate iteration tasks first")
        require(sum(tasks[j]["hours"] for j in ids)<=value["hours"],"Over iteration budget")
        p["iteration"]=dict(id=i,tasks=ids,hours=value["hours"])
    elif action=="milestone":
        require(i not in p["milestones"],"Duplicate milestone")
        p["milestones"][i]=dict(goal=value["goal"],criteria=value["criteria"],due=value["due"],committed=False)
    elif action=="commit":
        m=p["milestones"][i]
        require(not m["committed"],"Already committed")
        ids=[j for j,t in tasks.items() if t["milestone"]==i]
        require(ids,"Empty milestone")
        m["committed"]=True
        p["baseline"].extend(ids)
    elif action=="reschedule":
        p["milestones"][i]["due"]=value
    elif action=="risk":
        p["risks"][i]=value
    elif action=="decision":
        require(i not in p["decisions"],"Duplicate decision")
        p["decisions"][i]=dict(question=value["question"],owner=value["owner"],due=value["due"],resolution="")
    elif action in ("resolve","reopen"):
        d=p["decisions"][i]
        if action=="reopen":
            require(d["resolution"],"Already open")
            reset(p,[j for j,t in tasks.items() if i in t["decisions"]],value)
            d["resolution"]=""
        else:
            require(not d["resolution"] and value,"Reopen before changing a decision")
            d["resolution"]=value
    elif action=="capacity":
        p["capacity"][i]=int(value)
    elif action in ("add","revise"):
        allowed={"title","milestone","owner","priority","epic","feature","phase","component","deps",
                 "decisions","checks","needs","paths","hours","high","subtasks"}
        require(isinstance(value,dict) and value.keys()<=allowed,"Invalid task definition")
        if action=="add":
            require(i not in tasks,"Duplicate task")
            tasks[i]=task(**value)
        else:
            require("milestone" not in value,"Cancel and add a new task to move milestones")
            reset(p,[i],"Contract or plan revision")
            tasks[i].update(value)
    else:
        t=tasks[i]
        state=t["state"]
        if action=="priority":
            t["priority"]=value
        elif action in ("invalidate","cancel"):
            require(value and state!="Cancelled","Provide a reason for an active task")
            reset(p,[i],value)
            if action=="cancel":
                t.update(state="Cancelled",block="")
        elif action=="block":
            require(value and state not in ("Done","Cancelled"),"Cannot block this task")
            t.update(state="Backlog",block=value)
        elif action=="unblock":
            require(t["block"],"No manual block")
            t.update(block="",waiting=now())
        elif action=="start":
            require(rows[i]["status"]=="Ready","Task is not ready")
            t.update(state="Running",started=now(),worker=value or t["owner"])
        elif action=="pause":
            require(state=="Running","Task is not running")
            t["state"]="Paused"
        elif action=="resume":
            require(state=="Paused","Task is not paused")
            t.update(state="Backlog",waiting=now())
        elif action=="submit":
            require(state=="Running" and value,"Submit a running task with a revision")
            t.update(state="Verification",revision=value,evidence={},reviewer="",approved=False)
        elif action=="verify":
            require(state=="Verification" and value["revision"]==t["revision"],"Wrong state or stale revision")
            checks=value["checks"]
            require(set(checks)==set(t["checks"]) and all(isinstance(v,str) and v.strip() for v in checks.values()),"Expected one passing artifact reference per required check")
            t.update(state="Review",evidence=checks)
        elif action=="review":
            require(state=="Review" and value and value!=t["owner"] and not t["reviewer"],"Independent reviewer required")
            t.update(reviewer=value,state="Review" if t["high"] else "Done")
        elif action=="approve":
            require(state=="Review" and t["high"] and t["reviewer"],"Independent review required first")
            t.update(approved=True,state="Done")
        elif action=="reject":
            require(state in ("Verification","Review") and value,"Reject with a reason")
            reset(p,[i],value)
        else:
            raise ValueError("Unknown action")
    p["events"].append(dict(at=now(),action=action,id=i,detail=value))
    if action in ("review","approve") and tasks[i]["state"]=="Done":
        p["events"][-1]["accepted"]=True
    return snapshot(p)

def project(name, demo=False):
    p=dict(name=name,capacity={"agents":2,"devices":1,"reviewers":1},tasks={},milestones={},
           decisions={},risks={},events=[],baseline=[])
    if demo:
        p["milestones"]["M1"]=dict(goal="Asynchronous transfer",criteria="T01–T11 accepted with device and performance evidence",due="2027-01-31",committed=True)
        p["decisions"]={
            "D-07":dict(question="Approve joint completion fallback?",owner="Runtime lead",due="Before T08",resolution=""),
            "D-08":dict(question="Approve p99 measurement contract?",owner="Performance lead",due="Before T11",resolution="")}
        for n,(title,deps,component,checks,hours) in enumerate([
            ("Define publication and visibility",[],"architecture",["contract"],3),
            ("Reject invalid traces",[1],"simulator",["negative"],4),
            ("Protect source leases",[1],"runtime",["leases"],6),
            ("Deduplicate notifications",[1],"runtime",["epochs"],3),
            ("Simulate reordered events",[2],"simulator",["interleavings"],5),
            ("Push completion",[3,4,5],"runtime",["push"],6),
            ("Pull release",[3,4,5],"runtime",["pull"],6),
            ("Gate early reuse",[6,7],"runtime",["fallback","early"],4),
            ("Randomize interleavings",[8],"simulator",["seeds"],6),
            ("Qualify device ordering",[9],"hardware",["hardware"],8),
            ("Compare bandwidth and p99",[10],"performance",["benchmark"],4)],1):
            i=f"T{n:02}"
            t=task(title,"M1",component+" lead","P0" if n==8 else "P1",
                   deps=[f"T{j:02}" for j in deps],component=component,hours=hours,
                   decisions={8:["D-07"],11:["D-08"]}.get(n,[]),checks=checks,
                   high=n in (6,7,8,10),paths=["src/"+component+"/"+i],
                   needs={"agents":1,"devices":1} if n>=10 else {"agents":1},
                   epic="Transfer protocol",phase="Design" if n==1 else "Verification" if n>=9 else "Implementation")
            p["tasks"][i]=t
        p["baseline"]=list(p["tasks"])
        p["iteration"]=dict(id="Week 1",tasks=["T01","T02","T03","T04","T05"],hours=24)
        p["risks"]["R1"]="Confirm independent read completion evidence before enabling early reuse."
        p["name"]+=" · Simulated example"
    p["events"].append(dict(at=now(),action="init",id="project",detail=p["name"]))
    return p
