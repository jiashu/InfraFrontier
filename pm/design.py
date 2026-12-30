"""Review design contracts and bind implementation to approved inputs."""
from .architecture import approved,model,text
from .engineering import identifier
from .registry import get
from .specifications import latest
from .model import require

KINDS={"hld","lld","interface"}


def operations(row):
    require(row["type"]=="interface","Choose an interface")
    result={}
    for op in row["metadata"]["operations"]:
        name=identifier(op["name"])
        require(name not in result,"Repeated operation")
        for k in ("parameters","returns","errors"):
            text(op[k])
        result[name]=op
    require(result,"Missing interface operations")
    return result


def validate(project,row):
    kind=row["type"]
    require(kind in KINDS,"Expected design artifact")
    meta=row["metadata"]
    name=identifier(meta["component"])
    inputs=[get(project,d["id"],d["revision"]) for d in row["dependencies"]]
    def parent(t):
        matches=[r for r in inputs if r["type"]==t]
        require(len(matches)==1,"One direct "+t+" reference required")
        return matches[0]
    if kind=="hld":
        arch=parent("architecture")
        require(name in model(project,arch),"Unknown component")
        text(meta["interactions"])
        return arch
    hld=parent("hld")
    require(hld["metadata"]["component"]==name,"Component mismatch")
    arch=validate(project,hld)
    if kind=="interface":
        operations(row)
    else:
        for field in ("algorithm","data","states","sequence","failure","verification"):
            text(meta[field])
        require(isinstance(meta["paths"],list) and meta["paths"] and all(isinstance(p,str) and p
                for p in meta["paths"]),"Define candidate paths")
        interfaces=[r for r in inputs if r["type"]=="interface"]
        require(interfaces,"Link interface contracts")
        for interface in interfaces:
            require(interface["metadata"]["component"]==name and
                    any(d["id"]==hld["id"] and d["revision"]==hld["revision"]
                        for d in interface["dependencies"]),"Unmatched interface")
            operations(interface)
    return arch


def package(root,project,key):
    row=get(project,key)
    require(row["type"]=="lld","Expected LLD")
    arch=validate(project,row)
    approved(root,project,row)
    return dict(id=key,revision=row["revision"],sha256=row["sha256"],spec=row["metadata"],
                requirements=arch["metadata"]["requirements"],
                interfaces={d["id"]:operations(get(project,d["id"])) for d in row["dependencies"]
                            if get(project,d["id"])["type"]=="interface"})


def check_task(root,project,task):
    if not task.get("design"):
        return
    bound=task["design"]
    fresh=package(root,project,bound["id"])
    require(fresh==bound and set(task["paths"])<=set(fresh["spec"]["paths"]) and
            set(task["requirements"])<=set(fresh["requirements"]) and
            task["component"]==fresh["spec"]["component"],"Stale or mismatched design binding")


def command(root,project,args,owner=False):
    rows=latest(project,KINDS)
    match args:
        case ["list"]:
            return rows
        case ["interfaces",key]:
            row=rows[key]
            return operations(row) if row["type"]=="interface" else package(root,project,key)["interfaces"]
        case ["compatibility",key,a,b]:
            old,new=[operations(get(project,key,r)) for r in (a,b)]
            broken=[n for n,op in old.items() if n not in new or
                    any(op[f]!=new[n][f] for f in ("parameters","returns","errors"))]
            return dict(compatible=not broken,breaking=broken,added=sorted(set(new)-set(old)))
        case ["propose-tasks",key]:
            item=package(root,project,key)
            return dict(title="Implement "+rows[key]["title"],component=item["spec"]["component"],
                        paths=item["spec"]["paths"],requirements=[k for k in item["requirements"] if k in project["requirements"]],design_id=key)
        case ["bind",task,key]:
            require(owner and project["tasks"][task]["state"]=="Backlog","Owner and backlog task required")
            require(not project.get("integration"),"Integration already recorded")
            target=project["tasks"][task]
            target["design"]=package(root,project,key)
            check_task(root,project,target)
            return dict(task=task,design=key,revision=target["design"]["revision"])
        case ["coverage"] | ["validate"]:
            errors={}
            for key,row in rows.items():
                try:
                    validate(project,row)
                    approved(root,project,row)
                except (KeyError,ValueError,TypeError,OSError,AttributeError) as exc:
                    errors[key]=str(exc)
            gaps=[]
            for key,t in project["tasks"].items():
                try:
                    require(t.get("design"),"Unbound")
                    check_task(root,project,t)
                except (KeyError,ValueError,TypeError,OSError,AttributeError):
                    gaps.append(key)
            require(args==["coverage"] or not gaps and not errors,f"Missing bindings {gaps}, errors {errors}")
            return dict(gaps=gaps,errors=errors)
        case _:
            raise ValueError("Unknown design operation")
