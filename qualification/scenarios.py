"""Local, declarative qualification scenarios. Never execute scenario-supplied code."""
import fcntl
from html import escape
import json
from pathlib import Path
import subprocess
import sys
import uuid
import yaml
from pm.engineering import HOME,load,role,identifier,digest
from pm.lifecycle import PROFILES,fingerprint
from pm.model import now,require
from pm.onboard import fields,status,location
from pm.render import save
from .evidence import assess

SUITES={
    "feature": "lifecycle.Lifecycle.test_feature",
    "bugfix": "lifecycle.Lifecycle.test_bugfix",
    "optimization": "lifecycle.Lifecycle.test_optimization",
    "requirements-change": "lineage.Lineage.test_invalidation",
    "design-change": "design.Design.test_contract",
    "rejection": "reviews.Reviews.test_roundtrip",
    "interruption": "continuity.Continuity.test_resume",
    "integration-failure": "operations.Operations.test_exact_integration",
    "restore": "archive.Archive.test_drill",
    "multi-project": "portfolio.Portfolio.test_concurrent"
}


def inside(parent,value):
    require(not Path(value).is_absolute() and ".." not in Path(value).parts,"Use relative scenario paths")
    path=location(parent,value)
    require(path.is_relative_to(parent),"Input outside scenario")
    return path


def parse(file):
    file=Path(file).resolve()
    folder=file.parent
    data=fields(load(file),"version scenario inputs requirements verification acceptance review")
    desc=fields(data["scenario"],"id name workflow")
    identifier(desc["id"])
    require(type(data["version"]) is int and data["version"]==1 and desc["workflow"] in PROFILES
            and isinstance(desc["name"],str) and desc["name"].strip(),"Invalid v1 scenario")
    mode=fields(data["review"],"mode")["mode"]
    require(mode in ("human","simulated"),"Unknown review mode")
    refs=fields(data["verification"],"plans")["plans"]
    require(isinstance(refs,list) and refs,"Expected at least one reviewed plan")
    plans={}
    for ref in refs:
        fields(ref,"id file sha256")
        name=identifier(ref["id"])
        path=inside(folder,ref["file"])
        raw=path.read_bytes()
        require(name not in plans and digest(raw)==ref["sha256"],"Duplicate or changed plan")
        spec=yaml.safe_load(raw)
        if mode=="simulated":
            fields(spec,"version suite")
            require(spec["version"]==1 and spec["suite"] in SUITES,"Unknown simulation")
            if spec["suite"] in {"feature","optimization","bugfix"}:
                require(desc["workflow"]==spec["suite"],"Workflow differs from simulation")
        else:
            fields(spec,"version checks")
            require(spec["version"]==1 and isinstance(spec["checks"],dict) and spec["checks"],"Expected task checks")
            for task,checks in spec["checks"].items():
                identifier(task)
                require(isinstance(checks,list) and checks and all(identifier(c) for c in checks),"Expected check IDs")
        plans[name]=spec
    result=dict(scenario=desc,mode=mode,plans=plans,manifest=digest(file.read_bytes()),
                version=(HOME/"VERSION").read_text().strip())
    if mode=="simulated":
        require(not set(data)&{"inputs","requirements","acceptance"},"Simulation has fixed acceptance criteria")
    else:
        policies=fields(data.get("requirements",{}),"minimum_tasks require_traceability require_change_rehearsal require_recovery_drill")
        minimum=policies.get("minimum_tasks",1)
        require(type(minimum) is int and minimum>0 and all(type(v) is bool for k,v in policies.items()
                if k!="minimum_tasks"),"Invalid requirements")
        criteria=dict(required_coverage=1.0,unresolved_critical_defects=0,unauthorized_approvals=0)
        acceptance=fields(data.get("acceptance",{})," ".join(criteria))
        require(all(type(v) in (int,float) and criteria[k]==v for k,v in acceptance.items()),"Require complete coverage and zero exceptions")
        inputs=fields(data["inputs"],"project baseline archive digest")
        config=inside(folder,inputs["project"])
        baseline=inside(folder,inputs["baseline"])
        manifest=load(config)
        root=location(config.parent,manifest["workspace"]["destination"])
        require(root.is_relative_to(folder) and root!=folder,"Keep managed copy under scenario directory")
        record=status(root)
        require(record and record["managed"] and record["id"]==manifest["project"]["id"]
                and ("manifest" not in record or record["manifest"]==digest(config.read_bytes()))
                and record["workflow"]==desc["workflow"] and
                digest(baseline.read_bytes())==digest(root.with_name(root.name+".private").joinpath("baseline").read_bytes()),
                "Expected matching onboarded baseline and workflow")
        result.update(project=str(root),project_id=record.get("project_id"),onboarding=record["fingerprint"],configuration=digest(config.read_bytes()),
                      baseline=digest(baseline.read_bytes()),requirements=policies,acceptance=criteria)
        if "archive" in inputs or "digest" in inputs:
            result.update(archive=str(inside(folder,inputs["archive"])),archive_digest=inputs["digest"])
    result["fingerprint"]=fingerprint(result)
    return result


def evaluate(plan,key,recovery=None):
    root=Path(plan["project"])
    with (root/".project/.lock").open("r") as lock:
        fcntl.flock(lock,fcntl.LOCK_SH)
        project=load(root/".project/project.yaml")
        require(project.get("project_id")==plan["project_id"],"Scenario project mismatch")
        params=(Path(plan["archive"]),plan["archive_digest"]) if "archive" in plan else ()
        if recovery:
            require(not params,"Archive already pinned")
            params=(Path(recovery[0]).resolve(),recovery[1])
        report=assess(root,project,*params)
        req=plan["requirements"]
        gates=dict(report["evidence"])
        for name,flag in (("recovery","recovery_drill"),("change_rehearsal","change_rehearsal"),("traceability","traceability")):
            if not req.get("require_"+flag,True):
                gates.pop(name)
        gates["tasks"]=len(project["tasks"])>=req.get("minimum_tasks",1)
        gates["workflow"]=report["project"]["workflow"]==plan["scenario"]["workflow"]
        for name,spec in plan["plans"].items():
            gates["checks."+name]=all(set(checks)<=set(project["tasks"][task].get("evidence",{}))
                                       for task,checks in spec["checks"].items())
        missing=[k for k,v in gates.items() if not v]
        signer=role(project,key,"release") if key and not missing else None
        if not signer:
            missing.append("release_signoff")
        return dict(status="blocked" if missing else "passed",missing=missing,assessment=report,signer=signer)


def publish(folder,state,update=True):
    raw=json.dumps(state,indent=2,ensure_ascii=False)
    if update:
        save(folder/"state.json",raw)
    save(folder/"report.json",raw)
    save(folder/"report.md","# Qualification\n\n"+"\n".join("    "+line for line in raw.split("\n"))+"\n")
    save(folder/"report.html",'<!doctype html><meta charset="utf-8"><title>Qualification</title><pre>'+escape(raw)+'</pre>')


def run(folder,file=None,key=None,recovery=None):
    folder=Path(folder).resolve()
    if file:
        plan=parse(file)
        if plan.get("project"):
            require(not folder.is_relative_to(Path(plan["project"])),"Keep reports outside managed project")
        folder.mkdir(mode=0o700,parents=True)
        state=dict(schema=1,run=uuid.uuid4().hex,file=str(Path(file).resolve()),plan=plan,
                   status="pending",history=[],completed=[])
        publish(folder,state)
    with (folder/".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        state=load(folder/"state.json")
        plan=parse(state["file"])
        require(state["plan"]==plan,"Scenario inputs changed. Start a new run")
        if state["status"] in ("passed","failed"):
            return state
        if plan["mode"]=="simulated":
            for name,spec in plan["plans"].items():
                if name in state["completed"]:
                    continue
                if state.get("running"):
                    state.update(status="blocked",missing=["interrupted test needs a fresh output"])
                    break
                state.update(status="running",running=name)
                publish(folder,state)
                test="tests.test_"+SUITES[spec["suite"]]
                result=subprocess.run([sys.executable,"-m","unittest",test],cwd=HOME,capture_output=True)
                log=result.stdout+result.stderr
                save(folder/(name+".log"),log.decode(errors="replace"))
                state.pop("running")
                state["history"].append(dict(time=now(),plan=name,log=digest(log),exit=result.returncode))
                if result.returncode or b"skipped=" in log:
                    state["status"]="failed"
                    break
                state["completed"].append(name)
                state["status"]="pending"
                publish(folder,state)
            else:
                state["status"]="passed"
        else:
            if recovery:
                require("recovery" not in state or state["recovery"]==recovery,"Archive changed")
                state["recovery"]=recovery
            state.update(evaluate(plan,key,state.get("recovery")))
        state["history"].append(dict(time=now(),status=state["status"],missing=state.get("missing",[])))
        publish(folder,state)
        return state


def command(args,key):
    match args:
        case ["validate"|"preview",file]:
            return parse(file)
        case ["run",file,folder]:
            return run(folder,file)
        case ["resume",folder,archive,expected]:
            return run(folder,key=key,recovery=[str(Path(archive).resolve()),expected])
        case ["resume",folder]:
            return run(folder,key=key)
        case ["report"|"status",folder]:
            state=load(Path(folder)/"state.json")
            if args[0]=="report":
                publish(Path(folder),state,False)
            return state
        case ["compare",left,right]:
            a,b=[load(Path(f)/"state.json") for f in (left,right)]
            return dict(same_inputs=a["plan"]==b["plan"],statuses=[a["status"],b["status"]],
                        added=sorted(set(b.get("missing",[]))-set(a.get("missing",[]))),
                        resolved=sorted(set(a.get("missing",[]))-set(b.get("missing",[]))))
    raise ValueError("Unknown scenario operation")
