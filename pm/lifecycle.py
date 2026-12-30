"""Opt-in cycle policies. Recompute evidence before each protected transition."""
import json
from graphlib import TopologicalSorter
from .model import now,require
from .engineering import digest,load
from .registry import records,TYPES
from .specifications import KINDS,latest
from .architecture import approved
from .reviews import ROLES

PROFILES={"greenfield","brownfield","feature","bugfix","optimization","migration","research"}
STAGES=("requirements","architecture","design","planning","implementation","verification","integration")
CORE={"requirements","planning","implementation","verification","integration"}
DEFAULTS={"requirements":["requirement"],"architecture":["architecture","adr"],
          "design":["hld","interface","lld"],"verification":["test-specification","test-case"],
          "integration":["integration"]}


def fingerprint(data):
    return digest(json.dumps(data,sort_keys=True,allow_nan=False).encode())


def profile(name):
    if name not in PROFILES:
        return load(name)
    stages=[]
    for stage in STAGES:
        if name in ("bugfix","research") and stage not in CORE:
            continue
        stages.append(dict(id=stage,depends_on=[stages[-1]["id"]] if stages else [],
                           required_artifacts=DEFAULTS.get(stage,[])))
    return dict(name=name,version=1,stages=stages)


def validate(profile):
    require(set(profile)=={"name","version","stages"} and profile["version"]==1
            and profile["name"],"Invalid workflow")
    stages={}
    for row in profile["stages"]:
        key=row["id"]
        require(key in STAGES and key not in stages and row.keys()<=
                {"id","depends_on","required_artifacts","approval_roles","require_all_checks","optional"},
                "Invalid stage")
        deps=row.get("depends_on",[])
        require(isinstance(deps,list) and set(deps)<=set(STAGES),"Unknown stage dependencies")
        kinds=row.get("required_artifacts",[])
        require(isinstance(kinds,list) and set(kinds)<=TYPES,"Unknown artifact type")
        require(set(row.get("approval_roles",[]))<=ROLES.keys(),"Unknown approval role")
        require(row.get("require_all_checks",True) is True,"Checks cannot be disabled")
        require(isinstance(row.get("optional",[]),list) and set(row.get("optional",[]))<=TYPES
                and not set(row.get("optional",[])).intersection(set(DEFAULTS.get(key,[]))|set(kinds)),
                "Invalid optional artifact")
        stages[key]=deps
    require(CORE<=stages.keys() and all(set(v)<=stages.keys() for v in stages.values()),"Missing core stage")
    order=list(TopologicalSorter(stages).static_order())
    ancestors={}
    for name in order:
        ancestors[name]=set(stages[name])
        for parent in stages[name]:
            ancestors[name].update(ancestors[parent])
    for key in CORE:
        require({k for k in CORE if STAGES.index(k)<STAGES.index(key)}<=ancestors[key],"Missing core dependency")
    for name in ("architecture","design"):
        if name in stages:
            require(name in ancestors["planning"],"Complete design stages before planning")
    return order


def inputs(root,p,stage):
    from . import specifications,architecture,design,verification
    name=stage["id"]
    flow=p["lifecycle"]
    kinds=set(DEFAULTS.get(name,[]))|set(stage.get("required_artifacts",[]))
    kinds.update(k for k in stage.get("optional",[]) if name+"/"+k not in flow["exceptions"])
    selected={}
    if name=="integration":
        require(p.get("integration"),"CI integration required")
    for kind in sorted(kinds):
        rows=latest(p,KINDS if kind=="requirement" else {kind})
        require(rows,"Missing "+kind)
        for key,row in rows.items():
            approved(root,p,row)
            if kind=="integration":
                require(row["metadata"]["revision"]==p["integration"]["revision"],"Wrong integration revision")
            selected[key]=[row["revision"],row["sha256"]]
    roles={p["actors"][n]["role"] for k in selected for n in
           p["reviews"][records(p)[k][-1]["review"]]["approvals"] if n in p["actors"]}
    require(set(stage.get("approval_roles",[]))<=roles,"Required reviewer role absent")
    if name=="requirements":
        specifications.command(root,p,["validate"])
    elif name=="architecture":
        architecture.report(root,p,True)
    elif name=="design":
        design.command(root,p,["validate"])
    elif name=="planning":
        require(all(d["resolution"] for d in p["decisions"].values()),"Resolve decisions")
        selected["$plan"]={k:{field:t.get(field) for field in
            ("title","paths","requirements","owner","risk","component","design","deps","milestone","hours","budget")}
            for k,t in p["tasks"].items()}
        selected["$base"]=p["base"]
    elif name=="implementation":
        require(all(t["state"]=="Done" for t in p["tasks"].values()),"Outstanding tasks")
        selected["$tasks"]={k:[t["revision"],t["lease"]["id"]] for k,t in p["tasks"].items()}
    elif name=="verification":
        require(verification.report(root,p)["ready"],"Incomplete verification")
        selected["$results"]=p["test_runs"]
    elif name=="integration":
        from .operations import verify_release
        verify_release(root,p)
        selected["$revision"]=p["integration"]["revision"]
    return fingerprint(selected)


def gates(root,p):
    flow=p["lifecycle"]
    spec=flow["profile"]
    require(fingerprint(spec)==flow["digest"],"Workflow changed")
    rows={s["id"]:s for s in spec["stages"]}
    result={}
    for name in validate(spec):
        stage=rows[name]
        try:
            missing=[k for k in stage.get("depends_on",[]) if result[k]["status"]!="complete"]
            require(not missing,"Waiting for "+", ".join(missing))
            require(not p.get("artifact_holds") and not any(c["state"]=="pending" for c in p["changes"].values()),
                    "Resolve open changes")
            proof=fingerprint([inputs(root,p,stage),[result[k]["proof"] for k in stage.get("depends_on",[])]])
            status="complete" if flow["completed"].get(name)==proof else "ready"
            result[name]=dict(status=status,proof=proof)
        except (ValueError,KeyError,TypeError,AttributeError,OSError) as exc:
            result[name]=dict(status="blocked",reason=str(exc))
    return result


def guard(root,p,stage):
    if "lifecycle" in p:
        gate=gates(root,p)[stage]
        require(gate["status"]=="complete","Lifecycle "+stage+": "+gate.get("reason","owner advancement required"))


def command(root,p,args,owner):
    if args[:1]==["init"]:
        require(owner and "lifecycle" not in p and len(args)==2 and
                all(t["state"]=="Backlog" for t in p["tasks"].values()),"Owner and untouched backlog required")
        spec=profile(args[1])
        validate(spec)
        flow=p["lifecycle"]=dict(profile=spec,digest=fingerprint(spec),completed={},history=[],exceptions={})
        item=dict(action="init",profile=spec["name"],digest=flow["digest"])
    else:
        require("lifecycle" in p,"Initialize a lifecycle profile first")
        flow=p["lifecycle"]
        match args:
            case ["status"]:
                return dict(profile=flow["profile"],gates=gates(root,p),exceptions=flow["exceptions"]),False
            case ["gates"]:
                return gates(root,p),False
            case ["validate"]:
                require(fingerprint(flow["profile"])==flow["digest"],"Changed policy")
                return dict(order=validate(flow["profile"]),digest=flow["digest"]),False
            case ["history"]:
                return flow["history"],False
        require(owner,"Owner required")
        match args:
            case ["advance",stage]:
                gate=gates(root,p)[stage]
                require(gate["status"]=="ready",gate.get("reason","Already advanced"))
                flow["completed"][stage]=gate["proof"]
                item=dict(action="advance",stage=stage,proof=gate["proof"])
            case ["except",stage,kind,reason]:
                require(reason.strip() and any(s["id"]==stage and kind in s.get("optional",[])
                        for s in flow["profile"]["stages"]),"Specify optional input and reason")
                flow["exceptions"][stage+"/"+kind]=reason
                item=dict(action="except",stage=stage,kind=kind,reason=reason)
            case _:
                raise ValueError("Invalid lifecycle operation")
    item.update(actor="owner",at=now())
    flow["history"].append(item)
    return item,True
