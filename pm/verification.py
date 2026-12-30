"""Map reviewed test specifications to independently attested candidate evidence."""
from .architecture import approved, text
from .engineering import role
from .model import now, require
from .registry import get
from .specifications import latest
from .operations import archive_valid

KINDS={"test-specification","test-case"}


def validate(p,row):
    m=row["metadata"]
    inputs=[get(p,d["id"],d["revision"]) for d in row["dependencies"]]
    if row["type"]=="test-specification":
        text(m["strategy"])
        require(any(r["id"] in p["requirements"] for r in inputs),"Link a requirement")
        return
    text(m["expected"])
    text(m["procedure"])
    task=p["tasks"][m["task"]]
    req=m["requirement"]
    specs=[r for r in inputs if r["type"]=="test-specification"]
    require(len(specs)==1 and any(d["id"]==req for d in specs[0]["dependencies"]),
            "Link a test specification covering this requirement")
    require(req in task["requirements"] and p["requirements"][req]["checks"][m["check"]]==m["environment"],
            "Test contract mismatch")


def identity(row):
    m=row["metadata"]
    return m["task"],m["requirement"],m["check"]


def valid(root,p,row):
    try:
        validate(p,row)
        approved(root,p,row)
        return True
    except (KeyError,ValueError,TypeError,OSError,AttributeError):
        return False


def record(root,p,args,key):
    who=role(p,key,"ci")
    _,name,rev,sha,status,reason=args
    require(status in ("passed","failed","skipped") and reason.strip(),"Provide outcome and observation")
    row=get(p,name)
    require(row["type"]=="test-case" and str(row["revision"])==rev and valid(root,p,row),
            "Expected approved case revision")
    tid,req,check=identity(row)
    task=p["tasks"][tid]
    require(sha and sha==task["revision"] and task["state"] in ("Verification","Review","Done"),
            "Wrong candidate")
    require(not p.get("integration") and not any(r["status"]=="authorized" for r in p["releases"].values()),
            "Cannot revise integrated results")
    proof={}
    if status=="passed":
        require(task.get("attestation",{}).get("cases",{}).get(name)==row["revision"],
                "Collect evidence after approving the case")
        evidence=task["attestation"]["manifest"]["checks"][check]
        require(evidence["run"]==reason and archive_valid(root,evidence["sha256"]),
                "Use the attested run ID")
        proof=dict(digest=evidence["sha256"],run=reason)
    item=dict(case=name,revision=int(rev),candidate=sha,lease=task["lease"]["id"],actor=who,
              requirement=p["requirements"][req]["revision"],at=now(),outcome=status,note=reason,**proof)
    p.setdefault("test_runs",{}).setdefault(name,[]).append(item)
    return item


def report(root,p):
    cases=latest(p,{"test-case"})
    expected={(k,r,c) for k,t in p["tasks"].items() for r in t["requirements"]
              for c in p["requirements"][r]["checks"]}
    slots={key:[] for key in expected}
    outcomes={}
    for name,row in cases.items():
        if not valid(root,p,row):
            outcomes[name]="stale"
            continue
        tid,req,check=identity(row)
        task=p["tasks"][tid]
        history=p.get("test_runs",{}).get(name,[])
        state="missing"
        if history:
            run=history[-1]
            state=run["outcome"]
            if (run["revision"]!=row["revision"] or run["candidate"]!=task["revision"] or
                    run["lease"]!=task.get("lease",{}).get("id") or
                    run["requirement"]!=p["requirements"][req]["revision"] or
                    (state=="passed" and (task["evidence"].get(check)!=run["digest"] or
                                         not archive_valid(root,run["digest"])))):
                state="stale"
        outcomes[name]=state
        slots[tid,req,check].append(state)
    counts=dict(required=len(expected),specified=0,executed=0,passed=0)
    gaps=[]
    for slot,states in sorted(slots.items()):
        counts["specified"]+=bool(states)
        counts["executed"]+=bool(states) and set(states)<={"passed","failed"}
        counts["passed"]+=bool(states) and set(states)=={"passed"}
        if not states or set(states)!={"passed"}:
            gaps.append(dict(task=slot[0],requirement=slot[1],check=slot[2],results=states))
    return dict(coverage=counts,cases=outcomes,gaps=gaps,
                ready=bool(expected) and not gaps and set(outcomes.values())=={"passed"})


def gate(root,p):
    if latest(p,KINDS):
        require(report(root,p)["ready"],"Incomplete verification cases")


def command(root,p,args,key=None):
    match args:
        case ["record",*_]:
            return record(root,p,args,key)
        case ["plan",req]:
            require(req in p["requirements"],"Unknown requirement")
            return dict(checks=p["requirements"][req]["checks"],
                        cases=[k for k,r in latest(p,{"test-case"}).items()
                               if r.get("metadata",{}).get("requirement")==req])
        case ["cases"]:
            return latest(p,{"test-case"})
        case ["coverage"] | ["gaps"]:
            return report(root,p)[args[0]]
        case ["defects"]:
            return {k:v for k,v in p.get("test_runs",{}).items() if any(i["outcome"]=="failed" for i in v)}
        case ["report"]:
            return dict(report(root,p),history=p.get("test_runs",{}))
        case _:
            raise ValueError("Unknown verification operation")
