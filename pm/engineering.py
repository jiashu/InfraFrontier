"""Engineering baseline and revision-bound governance for managed projects."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import hashlib
import json
import os
import re
import secrets
import stat
import tempfile
import subprocess
import yaml

from .actions import apply, reset, task
from . import fleet, github, operations
from .validators import from_artifact, valid_spec, number
from .model import now, require, snapshot, validate
from .render import save

HOME = Path(__file__).resolve().parents[1]
COMMANDS = "rotate revoke deployment-result guidance-import guidance bootstrap baseline cycle decide change trace reconcile architecture enroll dispatch checkpoint recover handoff discard-handoff finish attest github-attest review integrate release rollback close".split()


def digest(value):
    return hashlib.sha256(value).hexdigest()


def git(root, *args):
    proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True)
    require(proc.returncode == 0, proc.stderr.strip() or "Git check failed")
    return proc.stdout.rstrip("\n")


def head(root):
    return git(root, "rev-parse", "--verify", "HEAD")


def load(path):
    data = yaml.safe_load(Path(path).read_text())
    require(isinstance(data, dict), "Expected a YAML mapping")
    return data


def key_digest(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    with os.fdopen(os.open(path,flags),"rb") as stream:
        info = os.fstat(stream.fileno())
        require(stat.S_ISREG(info.st_mode) and info.st_uid==os.geteuid() and not info.st_mode & 0o077,
                "Use a private regular key file owned by the current account (chmod 600)")
        raw = stream.read(1024)
        require(len(raw)<1024 and raw.strip(),"Invalid key file")
        return digest(raw.strip())


def owner(p, key):
    return bool(key and secrets.compare_digest(key_digest(key),p["authority"]))


def role(p, key, expected):
    require(key, "Provide --actor-key for " + expected)
    fingerprint = key_digest(key)
    for name, record in p["actors"].items():
        if record["role"] == expected and secrets.compare_digest(record["key"], fingerprint):
            return name
    raise ValueError("Unrecognized " + expected + " key")


def identifier(value):
    require(isinstance(value,str) and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*",value), "Invalid identifier")
    return value


def templates(profile):
    profile = identifier(profile)
    data = load(HOME/"profiles"/(profile+".yaml"))
    files = {"AGENTS.md": HOME/"templates/AGENTS.md",
             ".engineering/project.yaml": HOME/"profiles"/(profile+".yaml"),
             ".engineering/policy.yaml": HOME/"policies/default.yaml"}
    for name in ("architecture","adr","component","plan","report","requirement"):
        files["docs/templates/"+name+".md"] = HOME/"templates"/(name+".md")
    for src in (HOME/"skills").glob("*/*/SKILL.md"):
        files[f".agents/skills/{src.parent.name}/SKILL.md"] = src
    return data,files


def bootstrap(root, profile="generic"):
    from shutil import copyfile
    data,files=templates(profile)
    for name,src in files.items():
        dst = root/name
        require(dst.resolve().is_relative_to(root.resolve()),"Path leaves project")
        if not dst.exists():
            dst.parent.mkdir(exist_ok=True,parents=True)
            copyfile(src,dst)
    lock = {name:digest((root/name).read_bytes()) for name in files}
    dst = root/".engineering/inputs.lock.yaml"
    if not dst.exists():
        save(dst,yaml.safe_dump(lock))
    require(load(dst)==lock,"Installed files differ from lock. Review before updating inputs.")
    return data


def rule(r):
    for key in ("owner","source","scenario","adr","contract","acceptance"):
        require(isinstance(r.get(key),str) and r[key].strip(),"Missing requirement "+key)
    require(type(r["revision"]) is int and r["revision"]>0,"Invalid requirement revision")
    require(isinstance(r["checks"],dict) and r["checks"],"Missing check environments")
    rules = r.get("validators",{})
    require(isinstance(rules,dict) and rules.keys()<=r["checks"].keys(),"Validator without a check")
    for name,spec in rules.items():
        valid_spec(spec,r["checks"][name])
    for check,env in r["checks"].items():
        identifier(check)
        identifier(env)
        if env=="benchmark":
            b=r["benchmark"]
            require(b["workload"] and type(b["samples"]) is int and b["samples"]>1 and b["unit"] and number(b["maximum"]),"Missing benchmark contract")


def refs(p,t):
    return {k:p["requirements"][k]["revision"] for k in t["requirements"]}


def validators(p,t):
    rules = {}
    for key in t["requirements"]:
        for name,spec in p["requirements"][key].get("validators",{}).items():
            require(rules.setdefault(name,spec)==spec,"Conflicting check validators")
    return rules


def expected(p,t):
    validators(p,t)
    result={}
    for req in t["requirements"]:
        for check,env in p["requirements"][req]["checks"].items():
            require(result.setdefault(check,env)==env,"Conflicting check environment")
    return result


def scope(p,i):
    t=p["tasks"][i]
    paths=t["paths"]
    require(paths and all(Path(x).parts and Path(x).parts[0] not in p["policy"]["protected"] for x in paths),
            f"{i}: missing or protected write scope")
    require(t["risk"] in ("R0","R1","R2","R3","R4") and t["autonomy"] in ("L0","L1","L2","L3","L4"),"Invalid policy levels")
    require(t["requirements"] and set(t["requirements"])<=p["requirements"].keys(),"Unlinked task")
    require(set(t["checks"])==set(expected(p,t)),"Check mapping differs from baseline")
    if any(any(str(path).startswith(prefix) for prefix in p["policy"]["critical"]) for path in t["paths"]):
        require(t["risk"]=="R4","Critical paths require R4 at baseline")
    if t["risk"]=="R4":
        # Policies created before environment selection required hardware for every R4.
        required=p["policy"].get("r4_environments",["hardware"])
        require(isinstance(required,list) and all(isinstance(x,str) and x for x in required),
                "r4_environments must be a list of environment names")
        missing=set(required)-set(expected(p,t).values())
        require(t["high"],"R4 needs owner approval")
        require(not missing,"Missing R4 evidence environments: "+", ".join(sorted(missing)))
    if "hardware" in expected(p,t).values():
        require(t["needs"].get("devices",0)>0,"Hardware work must reserve device capacity")
    for field in ("minutes","attempts"):
        require(type(t["budget"][field]) is int and 0<t["budget"][field]<=p["policy"][field],"Invalid "+field)


def trace(p):
    result={}
    for k,r in p["requirements"].items():
        rule(r)
        linked=[i for i,t in p["tasks"].items() if k in t["requirements"]]
        require(linked, "Orphan requirement "+k)
        result[k]={**r,"tasks":linked,"pending":[i for i in linked if p["tasks"][i]["state"]!="Done"]}
    for i in p["tasks"]:
        scope(p,i)
    return result


def baseline(root,p,b):
    root=root.resolve()
    require(not p["tasks"] and not p["milestones"] and not p.get("managed"),"Use a fresh project for a managed baseline")
    require(b["requirements"] and b["tasks"],"Empty baseline")
    locked=load(root/".engineering/inputs.lock.yaml")
    for name,expected_hash in locked.items():
        src=root/name
        require(src.resolve().is_relative_to(root) and digest(src.read_bytes())==expected_hash,"Modified input: "+name)
        require(git(root,"rev-parse","HEAD:"+name)==git(root,"hash-object",str(src)),"Commit bootstrap files before baseline")
    require(not (root/".project/owner.key").exists(),"Move owner.key outside the project first")
    p.setdefault("registry", {"schema":1,"items":{}})
    p.update(managed=True,base=head(root),requirements=b["requirements"],changes={},actors={},releases={},
             policy=load(root/".engineering/policy.yaml"),profile=load(root/".engineering/project.yaml"))
    for k in p["requirements"]:
        identifier(k)
    for k,d in b.get("decisions",{}).items():
        require(d["owner"] and d["question"] and d["due"],"Incomplete decision")
        p["decisions"][identifier(k)]=dict(d,resolution="",revision=1)
    for k,m in b["milestones"].items():
        p["milestones"][identifier(k)]=dict(m,committed=True)
    for name,count in b.get("capacity",{}).items():
        p["capacity"][identifier(name)]=count
    p["github"] = github.policy(b["github"]) if "github" in b else None
    fleet.configure(p,b)
    for i,raw in b["tasks"].items():
        spec=dict(raw)
        require(spec.keys() <= set("milestone title owner priority component hours deps decisions requirements paths risk autonomy budget needs node phase epic feature subtasks".split()),"Unknown task fields")
        spec.setdefault("component",p["profile"].get("component","general"))
        spec.setdefault("risk","R2")
        spec.setdefault("autonomy","L2")
        spec.setdefault("budget",{"attempts":3,"minutes":45})
        fleet.place(p,spec)
        t=task(**spec,high=spec["risk"] in ("R3","R4"),attempt=0)
        t["checks"]=list(expected(p,t))
        p["tasks"][identifier(i)]=t
    p["baseline"]=list(p["tasks"])
    require(p["policy"]["autonomy"] in ("L0","L1","L2","L3","L4"),"Invalid project autonomy")
    validate(p)
    trace(p)


def affected(p,req):
    ids=[]
    for i in validate(p):
        t=p["tasks"][i]
        if req in t["requirements"] or set(ids).intersection(t["deps"]):
            ids.append(i)
    return ids


def change(p,args,authorized,root=None):
    op,key,value=args
    identifier(key)
    requests=p["changes"]
    old=requests.get(key)
    if op in ("propose","amend"):
        data=load(value)
        require((op=="propose" and not old) or (op=="amend" and old and old["state"]=="pending"),"Invalid change transition")
        req=data["requirement"]
        before=p["requirements"][req]
        after=data["proposed"]
        rule(after)
        require(after["revision"]==before["revision"]+1 and data["reason"] and data["rollback"],"Invalid revision or missing rollback")
        ids=affected(p,req)
        require(not any(set(ids)&set(c["affected"]) for k,c in requests.items() if k!=key and c["state"]=="pending"),"Overlapping change")
        require(not any(p["tasks"][i]["state"]=="Running" for i in ids),"Checkpoint affected workers first")
        cr=dict(data,state="pending",base=before,affected=ids,revision=old["revision"]+1 if old else 1)
        requests[key]=cr
        return cr
    require(authorized and old and old["state"]=="pending","Pending change and owner required")
    require(str(old["revision"])==value and old["base"]==p["requirements"][old["requirement"]],"Stale proposal")
    require(op in ("approve","reject","withdraw"),"Unknown change operation")
    if op=="approve":
        from .registry import records
        from .specifications import bound
        req=old["requirement"]
        if req in records(p):
            from .registry import check_source, get
            check_source(root.resolve(),get(p,req))
            old["document"]=bound(p,req,old["proposed"])
        p["requirements"][req]=old["proposed"]
        p.get("guidance",{}).pop(old["requirement"],None)
        reset(p,old["affected"],"Approved "+key)
        for i in old["affected"]:
            t=p["tasks"][i]
            t.update(checks=list(expected(p,t)),attempt=0)
        trace(p)
    old["state"]={"approve":"approved","reject":"rejected","withdraw":"withdrawn"}[op]
    return old


def changed_paths(root,base,sha):
    git(root,"merge-base","--is-ancestor",base,sha)
    return set(git(root,"diff","--no-renames","--name-only","-z",base,sha).split("\0"))-{""}


def check_diff(root,p,t,sha):
    from .checks import architecture
    architecture(root,p["policy"],sha)
    paths=changed_paths(root,t["lease"]["input_commit"],sha)
    validate_paths(p,t,paths)
    return sorted(paths)


def validate_paths(p,t,paths):
    require(paths,"No committed changes")
    for name in paths:
        require(any(Path(name).is_relative_to(a) for a in t["paths"]),"Outside task scope: "+name)
        require(Path(name).parts[0] not in p["policy"]["protected"],"Protected change")
        if any(name.startswith(x) for x in p["policy"]["critical"]):
            require(t["risk"]=="R4","Reclassify critical change as R4")


def commit_scoped(directory,p,t,i):
    require(head(directory)==t["lease"]["input_commit"],"Unexpected agent commit")
    paths=set()
    for args in (("diff","HEAD","--no-renames","--name-only","-z"),
                 ("ls-files","--others","--exclude-standard","-z")):
        paths.update(filter(None,git(directory,*args).split("\0")))
    validate_paths(p,t,paths)
    git(directory,"--literal-pathspecs","add","-A","--",*sorted(paths))
    staged=set(filter(None,git(directory,"diff","--cached","--no-renames","--name-only","-z").split("\0")))
    validate_paths(p,t,staged)
    git(directory,"commit","-qm","Implement "+i+" via InfraFrontier")


def coordination_id(p):
    inputs = [p["base"], sorted(p.get("cycles",{})), p["requirements"],p.get("guidance",{})]
    return digest(json.dumps(inputs,sort_keys=True).encode())


def dispatch(root,p,i,worker,node=None,expected_plan=None):
    from .lifecycle import guard as stage_guard
    stage_guard(root,p,"planning")
    if expected_plan is not None:
        require(coordination_id(p)==expected_plan,"Project inputs changed. Plan again.")
        node = node or None
    t=p["tasks"][i]
    from .design import check_task
    check_task(root,p,t)
    identifier(worker)
    require(t.get("node")==node,"Worker node mismatch. Use --runtime ssh for remote tasks")
    placement=fleet.reserve(p,t)
    if t.get("checkpoint"):
        t["previous_checkpoint"]=t.pop("checkpoint")
    require(worker not in p["actors"],"Independent actors cannot implement tasks")
    require(head(root)==p["base"],"Base changed. Reconcile the baseline first")
    require(not held(p,i),"Change request pending")
    require(min(t["autonomy"],p["policy"]["autonomy"])>="L1","Inspection only")
    require(t["attempt"]<t["budget"]["attempts"],"Attempt budget exhausted")
    require(not any(r.get("worker")==worker and r["state"]=="Running" for r in p["tasks"].values()),"Worker busy")
    from .continuity import read_patch, restore
    patch = read_patch(root,p,t,t["pending_handoff"]) if "pending_handoff" in t else None
    t.pop("handoff",None)
    apply(p,"start",i,worker,False)
    t["attempt"]+=1
    token=secrets.token_hex(10)
    path=root/".project"/"worktrees"/token
    path.parent.mkdir(exist_ok=True,parents=True)
    git(root,"worktree","add","--detach",str(path),p["base"])
    for dep in t["deps"]:
        sha=p["tasks"][dep]["revision"]
        git(path,"merge","--no-edit",sha)
    input_commit=head(path)
    if patch is not None:
        try:
            restore(path,t,patch)
        except (ValueError,OSError):
            # This fresh worktree has never been assigned to a worker.
            git(root,"worktree","remove","--force",str(path))
            raise
    t["effective_autonomy"]=min(t["autonomy"],p["policy"]["autonomy"])
    t["lease"]=dict(**placement,id=token,base=p["base"],input_commit=input_commit,inputs=refs(p,t),path=str(path),
                    expires=(datetime.now(timezone.utc)+timedelta(minutes=t["budget"]["minutes"])).isoformat())
    return t["lease"]


def check_lease(p,t,token):
    lease=t["lease"]
    require(t["state"]=="Running" and token==lease["id"],"Stale lease")
    require(datetime.now(timezone.utc)<datetime.fromisoformat(lease["expires"]),"Expired lease. Recover first")
    require(lease["inputs"]==refs(p,t) and lease["base"]==p["base"],"Changed inputs")
    return Path(lease["path"])


def artifacts(root,p,t,sha,manifest):
    from .identity import check
    check(p,manifest)
    require(manifest["revision"]==sha and manifest["requirements"]==refs(p,t),"Stale evidence")
    checks=expected(p,t)
    rules=validators(p,t)
    require(set(manifest["checks"])==set(checks),"Incomplete evidence")
    results={}
    for name,env in checks.items():
        info=manifest["checks"][name]
        require(info["environment"]==env and info["result"]=="pass" and info["run"],"Missing pass or wrong environment")
        if name in rules:
            require(info.get("validator")==rules[name],"Unapproved validator")
        if env=="hardware":
            require(info.get("device") and info.get("driver"),"Missing device provenance")
        if env=="benchmark":
            limits=[p["requirements"][r]["benchmark"] for r in t["requirements"] if name in p["requirements"][r]["checks"]]
            for limit in limits:
                require(info.get("workload")==limit["workload"] and type(info["samples"]) is int and info["samples"]>=limit["samples"] and number(info["observed"]) and
                        info["observed"]<=limit["maximum"] and info.get("unit")==limit["unit"],"Failed benchmark")
        path=Path(info["artifact"])
        data=path.read_bytes()
        require(data and digest(data)==info["sha256"],"Evidence digest mismatch")
        if p.get("bound_evidence"):
            header=json.loads(data.split(b"\n",1)[0])
            check(p,header)
            require((header["revision"],header["run"],header["check"])==(sha,info["run"],name),
                    "Wrong evidence header")
        if name in rules:
            measured = from_artifact(data,rules[name],env,sha,info["run"],name)
            require(all(info.get(k)==v for k,v in measured.items()),"Reported evidence differs from measured output")
        out=root/".project"/"artifacts"/digest(data)
        require(out.resolve()==root.resolve()/".project"/"artifacts"/digest(data),"Unexpected link in evidence archive")
        out.parent.mkdir(exist_ok=True,parents=True)
        if not out.exists():
            with tempfile.NamedTemporaryFile(dir=out.parent) as stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
                os.link(stream.name,out)
        require(digest(out.read_bytes())==out.name,"Corrupt archive")
        results[name]=out.name
    return results


def integration(root,p,path,actor):
    from .lifecycle import guard as stage_guard
    stage_guard(root,p,"verification")
    from .verification import gate
    gate(root,p)
    data=load(path)
    if 'project_id' in data:
        from .identity import check
        check(p,data)
    sha=head(root)
    require(sha==data["revision"] and set(data["tasks"])==set(p["tasks"]),"Integrated revision or scope mismatch")
    require(not any(c["state"]=="pending" for c in p["changes"].values()),"Open changes")
    require(not p.get("artifact_holds"),"Pending artifact change")
    require(all(d["resolution"] for d in p["decisions"].values()),"Open decisions")
    trace(p)
    paths=set()
    for i,t in p["tasks"].items():
        from .design import check_task
        check_task(root,p,t)
        require(t["state"]=="Done" and t["lease"]["inputs"]==refs(p,t),"Unaccepted or stale "+i)
        git(root,"merge-base","--is-ancestor",t["revision"],sha)
        paths.update(check_diff(root,p,t,t["revision"]))
        artifacts(root,p,t,sha,data["tasks"][i])
    from .checks import architecture
    architecture(root,p["policy"],sha)
    require(changed_paths(root,p["base"],sha)<=paths,"Unlinked integrated changes")
    operations.reviewed_tree(root,p,sha)
    return dict(revision=sha,actor=actor,at=now(),manifest=data)


def control(root,p,cmd,args,authorized,key,github_report=None):
    root=root.resolve()
    if cmd=="bootstrap":
        require(authorized and not p.get("managed"),"Bootstrap requires owner and fresh project")
        return bootstrap(root,*args)
    if cmd=="baseline":
        require(authorized,"Owner key required")
        baseline(root,p,load(args[0]))
        return trace(p)
    require(p.get("managed"),"Import a managed baseline first")
    if cmd in ("guidance","guidance-import"):
        require(len(args)==(4 if cmd=="guidance-import" else 3),"Expected requirement, revision, file and optional import digest")
        req,revision,file = args[:3]
        require(authorized,"Owner key required")
        require(str(p["requirements"][req]["revision"])==revision and head(root)==p["base"],
                "Expected current requirement revision and base")
        require(not any(req in t["requirements"] and t["state"]=="Running" for t in p["tasks"].values()),
                "Finish or recover affected workers first")
        notes = p.setdefault("guidance",{})
        if cmd=="guidance" and file=="-":
            require(req in notes,"No guidance to remove")
            del notes[req]
            return dict(removed=req)
        source = None
        if cmd=="guidance-import":
            from .proposals import import_note
            note,source = import_note(p["requirements"][req],file,args[3])
        else:
            with Path(file).open(encoding="utf8") as stream:
                note = stream.read(2001)
        require(len(note)<=2000 and note.strip(),"Provide 1 to 2000 characters of guidance")
        notes[req] = dict(revision=int(revision),note=note.strip(),at=now())
        result = dict(requirement=req,revision=int(revision),sha256=digest(note.strip().encode()))
        if source:
            notes[req]["source"] = result["source"] = source
        return result
    if cmd=="cycle":
        require(not p.get("artifact_holds"),"Resolve pending artifact revisions")
        require(authorized and p.get("integration"),"Owner and integrated baseline required")
        record=p["releases"][args[0]]
        require(record["status"]=="closed" and record["plan"]["revision"]==head(root)==p["integration"]["revision"],"Expected a closed release at HEAD")
        require(not any(r["status"]=="authorized" for r in p["releases"].values()),"Close active releases first")
        archive=p.setdefault("cycles",{})
        require(args[0] not in archive,"Release already archived")
        archive[args[0]]={k:p[k] for k in ("base","requirements","tasks","decisions","milestones","changes","baseline","risks")}
        from .registry import records
        archive[args[0]]["lifecycle"]=p.pop("lifecycle",None)
        archive[args[0]]["test_runs"]=p.pop("test_runs",{})
        archive[args[0]]["documents"]={k:rows[-1]["revision"] for k,rows in records(p).items()}
        archive[args[0]]["guidance"]=p.pop("guidance",{})
        archive[args[0]]["github"]=p.get("github")
        archive[args[0]]["nodes"]=p.get("nodes",{})
        actors,releases=p["actors"],p["releases"]
        p.update(tasks={},decisions={},milestones={},risks={},managed=False)
        p.pop("iteration",None)
        baseline(root,p,load(args[1]))
        p.update(actors=actors,releases=releases)
        require(not any(t["owner"] in actors for t in p["tasks"].values()),"Task owners cannot hold independent roles")
        return dict(previous=args[0],current=trace(p))
    if cmd=="reconcile":
        require(authorized and args[0]==p["base"],"Owner and exact old base required")
        require(not any(t["state"]=="Running" for t in p["tasks"].values()),"Recover workers first")
        require(not any(c["state"]=="pending" for c in p["changes"].values()),"Resolve pending changes")
        modified=changed_paths(root,p["base"],head(root))
        require(not any(Path(x).parts[0] in p["policy"]["protected"] for x in modified),"Review changed protected inputs separately")
        old=p["base"]
        p["base"]=head(root)
        require(old!=p["base"],"Unchanged base")
        p.pop("guidance",None)
        reset(p,list(p["tasks"]),"Reconciled base")
        for t in p["tasks"].values():
            t["attempt"]=0
        return dict(previous=old,current=p["base"])
    if cmd=="architecture":
        from .architecture import command
        return command(root.resolve(),p,args)
    if cmd=="trace":
        if args:
            from .lineage import command
            return command(root,p,cmd,args)
        return trace(p)
    if cmd=="decide":
        i,revision,outcome,reason=args
        d=p["decisions"][i]
        require(authorized and not d["resolution"] and str(d["revision"])==revision,"Owner and current open revision required")
        require(outcome in ("approve","reject","defer") and reason.strip(),"Decision and rationale required")
        d.update(outcome=outcome,rationale=reason,at=now())
        if outcome=="approve":
            d["resolution"]=reason
        elif outcome=="reject":
            d["revision"]+=1
        return d
    if cmd=="change":
        require(head(root)==p["base"],"Stale change base")
        return change(p,args,authorized,root)
    if cmd=="revoke":
        require(authorized,"Owner key required")
        name,reason=args
        require(name in p["actors"] and reason.strip(),"Choose an active actor and provide a reason")
        kind=p["actors"].pop(name)["role"]
        p.setdefault("retired",[]).append(name)
        return dict(actor=name,role=kind,reason=reason.strip())
    if cmd in ("enroll","rotate"):
        require(authorized,"Owner key required")
        if cmd=="rotate":
            name,path=args
            kind=p["actors"][name]["role"]
        else:
            name,kind,path=args
            require(name not in p["actors"] and name not in p.get("retired",[]),"Invalid or duplicate actor")
        identifier(name)
        from .reviews import ROLES
        require(kind in ROLES or kind in ("ci","release"),"Invalid or duplicate actor")
        require(not any(t.get("worker")==name or t["owner"]==name for t in p["tasks"].values()),"Actor must be independent")
        target=Path(path).resolve()
        require(not target.is_relative_to(root),"Keep keys outside the project")
        token=secrets.token_hex(32)
        with os.fdopen(os.open(target,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w") as file:
            file.write(token)
        p["actors"][identifier(name)]=dict(role=kind,key=digest(token.encode()))
        return dict(actor=name,role=kind)
    if cmd=="integrate":
        p["integration"]=integration(root,p,args[0],role(p,key,"ci"))
        return p["integration"]
    if cmd=="release":
        from .lifecycle import guard as stage_guard
        stage_guard(root,p,"integration")
        require(not p.get("artifact_holds"),"Resolve pending artifact revisions")
        actor=role(p,key,"release")
        tag,path=args
        identifier(tag)
        require(tag not in p["releases"],"Duplicate release")
        require(not any(r["status"]=="authorized" for r in p["releases"].values()),"Another rollout is active")
        data=load(path)
        record=p.get("integration")
        require(record and record["revision"]==head(root)==data["revision"],"No current integrated evidence")
        require(data["scenario"]=="pass" and data["rollback"] and data["monitor"] and data["stop"],"Missing rollout gates")
        if "deployment" in data:
            from .deployment import validate_target
            validate_target(data["deployment"])
        operations.verify_release(root,p)
        result=dict(actor=actor,at=now(),status="authorized",plan=data,integration=record,trace=trace(p))
        p["releases"][tag]=result
        return result
    if cmd=="deployment-result":
        from .deployment import receipt
        actor=role(p,key,"release")
        tag,file=args
        data=receipt(root,p,tag,load(file))
        record=p["releases"][tag]
        if data["status"]=="rolled_back":
            p.pop("integration",None)
        record.update(receipt=data,status=data["status"],operator=actor,outcome=data["observation"])
        return dict(tag=tag,receipt=data,operator=actor)
    if cmd in ("rollback","close"):
        actor=role(p,key,"release")
        tag,observation=args
        rec=p["releases"][tag]
        require(rec["status"]=="authorized" and observation.strip(),"Missing observation or inactive release")
        require(cmd=="rollback" or "deployment" not in rec["plan"],"Provide a deployment receipt")
        if cmd=="rollback":
            p.pop("integration",None)
        rec.update(status="rolled_back" if cmd=="rollback" else "closed",outcome=observation,operator=actor)
        return rec
    i=identifier(args[0])
    t=p["tasks"][i]
    if cmd=="dispatch":
        require(not any(p["decisions"][d].get("outcome")=="reject" for d in t["decisions"]),"Rejected decision")
        return dispatch(root,p,*args)
    if cmd=="handoff":
        from .continuity import handoff
        require(authorized,"Owner key required")
        return handoff(root,p,*args)
    if cmd=="discard-handoff":
        require(authorized and t["state"]=="Backlog" and "pending_handoff" in t,
                "Owner and queued handoff required")
        require(t["pending_handoff"]["source_lease"]==args[1],"Stale handoff")
        return dict(discarded=t.pop("pending_handoff")["sha256"])
    if cmd=="recover":
        require(authorized and t["state"]=="Running" and args[1].strip(),"Owner must confirm stopped worker and inspect side effects")
        expired=datetime.now(timezone.utc)>=datetime.fromisoformat(t["lease"]["expires"])
        apply(p,"pause",i,args[1],False)
        return dict(expired=expired,worktree=t["lease"]["path"],reason=args[1])
    if cmd in ("checkpoint","finish"):
        directory=check_lease(p,t,args[1])
        require(head(root)==p["base"],"Project HEAD changed")
        sha=head(directory)
        if cmd=="checkpoint":
            require(args[3:] in ([],["snapshot"],["periodic"]),"Invalid checkpoint mode")
            saved = t.get("checkpoint",{}).get("snapshot")
            if args[3:]:
                from .continuity import capture
                saved = capture(root,p,t,periodic=args[3]=="periodic")
                check_lease(p,t,args[1])
                if saved is None:
                    return dict(unchanged=True)
            t["checkpoint"]=dict(at=now(),revision=sha,note=args[2],path=str(directory))
            if saved:
                t["checkpoint"]["snapshot"]=saved
            return t["checkpoint"]
        from .design import check_task
        check_task(root,p,t)
        require(min(t["autonomy"],p["policy"]["autonomy"])>="L2" or authorized,"L1 requires owner handoff for a commit")
        if args[2:]==["commit-scoped"]:
            commit_scoped(directory,p,t,i)
            sha=head(directory)
            check_lease(p,t,args[1])
        require(not git(directory,"status","--porcelain"),"Commit all intended files before submission")
        t["diff"]=check_diff(root,p,t,sha)
        apply(p,"submit",i,sha,False)
        return dict(revision=sha,paths=t["diff"])
    if cmd in ("attest","github-attest","review"):
        from .design import check_task
        check_task(root,p,t)
        require(not held(p,i) and head(root)==p["base"],"Change pending or baseline moved")
        require(t["lease"]["inputs"]==refs(p,t),"Inputs changed")
        if cmd in ("attest","github-attest"):
            actor=role(p,key,"ci")
            require(t["state"]=="Verification","Task is not awaiting checks")
            if p.get("github") or cmd=="github-attest":
                require(cmd=="github-attest" and github_report and p.get("github")
                        and github_report["policy"]==p["github"]
                        and github_report["pr"]["revision"]==t["revision"]
                        and github_report["lease"]==t["lease"]["id"],
                        "Use github-attest TASK MANIFEST PR with current workflow evidence")
            data=load(args[1])
            result=artifacts(root,p,t,t["revision"],data)
            apply(p,"verify",i,dict(revision=t["revision"],checks=result),False)
            from .specifications import latest
            cases={k:r["revision"] for k,r in latest(p,{"test-case"}).items()
                   if r["status"]=="approved" and r["metadata"]["task"]==i}
            t["attestation"]=dict(actor=actor,manifest=data,cases=cases)
            if github_report:
                t["attestation"]["github"] = github_report
            return t["attestation"]
        actor=role(p,key,"review")
        require(args[1]==t["revision"] and actor!=t["worker"],"Stale or dependent review")
        apply(p,"review",i,actor,False)
        return dict(reviewer=actor,revision=t["revision"])
    raise ValueError("Unknown engineering command")


def held(p,i):
    return [k for k,ids in p.get("artifact_holds",{}).items() if i in ids]+[k for k,c in p.get("changes",{}).items() if c["state"]=="pending" and i in c["affected"]]


def guard(p,action,i,authorized):
    if not p.get("managed"):
        return
    require(action in ("approve","reject","priority","block","unblock","resume","invalidate",
                       "iteration","risk","capacity","reschedule","reopen"),"Use managed workflow commands")
    require(authorized,"Owner key required")
    require(not held(p,i),"Pending change request")
    if i in p["tasks"]:
        require(p["tasks"][i]["state"]!="Running","Stop and recover worker first")
    if action=="capacity":
        require(not i.startswith("remote."),"Node capacities come from the baseline")
    if action in ("reopen","invalidate"):
        require(not any(t["state"]=="Running" for t in p["tasks"].values()),"Reconcile workers before reopening decisions")
