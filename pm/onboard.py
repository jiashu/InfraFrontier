"""Preview a local Git snapshot and install only the reviewed inputs."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import yaml
from .engineering import HOME,digest,git,head,identifier,load,templates
from .model import require
from .lifecycle import PROFILES,fingerprint


def fields(data,allowed):
    require(isinstance(data,dict) and set(data)<=set(allowed.split()),"Unexpected configuration fields")
    return data


def inspect(source,revision="HEAD"):
    source=Path(source).resolve()
    require(Path(git(source,"rev-parse","--show-toplevel")).resolve()==source,"Expected repository root")
    sha=git(source,"rev-parse","--verify","--end-of-options",revision+"^{commit}")
    paths=git(source,"ls-tree","-rz","--name-only",sha).split("\0")[:-1]
    profiles=sorted(p.stem for p in (HOME/"profiles").glob("*.yaml"))
    suggested=[p for p in profiles if any(p in path.lower().split("/") for path in paths)]
    return dict(repository=str(source),revision=sha,dirty=bool(git(source,"--no-optional-locks","status","--porcelain")),
                files=len(paths),profiles=profiles,suggested=suggested or ["generic"])


def location(parent,value):
    require(isinstance(value,str) and value and "://" not in value,"Expected local path")
    path=Path(os.path.abspath(parent/value))
    for part in (path,*path.parents):
        if part.is_symlink():
            require(str(part) in ("/tmp","/var") and part.resolve()==Path("/private")/part.name,
                    "Symlink in input path")
    return path.resolve()


def preview(file):
    parent=Path(file).resolve().parent
    data=fields(load(file),"version project workspace engineering verification execution resources")
    project=fields(data["project"],"id name repository revision profile")
    workspace=fields(data["workspace"],"mode destination")
    require(type(data["version"]) is int and data["version"]==1 and workspace["mode"]=="isolated","Expected isolated v1 configuration")
    name=project["name"]
    require(isinstance(name,str) and name.strip() and not name.startswith("-"),"Invalid project name")
    src=location(parent,project["repository"])
    info=inspect(src,project.get("revision","HEAD"))
    dest=location(parent,workspace["destination"])
    private=dest.with_name(dest.name+".private")
    require(not dest.is_relative_to(src) and not private.is_relative_to(src),"Destination inside source")
    profile=identifier(project["profile"])
    _,files=templates(profile)
    eng=fields(data.get("engineering",{}),"baseline policy workflow")
    workflow=eng.get("workflow","feature")
    require(workflow in PROFILES,"Unknown lifecycle profile")
    execution=fields(data.get("execution",{}),"runtime configuration")
    runtime=execution.get("runtime")
    require(runtime in (None,"native","dsh","ssh","codex"),"Unknown runtime")
    resources=fields(data.get("resources",{}),"agents reviewers")
    require(all(type(n) is int and n>0 for n in resources.values()),"Invalid resource count")
    plans=fields(data.get("verification",{}),"plans").get("plans",[])
    require(isinstance(plans,list),"Expected plan paths")
    refs={k:eng[k] for k in ("baseline","policy") if k in eng}
    if "configuration" in execution:
        refs["configuration"]=execution["configuration"]
    refs.update({"plan-"+str(i):v for i,v in enumerate(plans)})
    inputs={}
    for key,value in refs.items():
        path=location(parent,value)
        require(path.is_file(),"Missing "+key)
        spec=load(path)
        if key=="configuration":
            require(not path.stat().st_mode&0o077 and not path.is_relative_to(src),"Keep private runtime settings external with mode 600")
            if runtime:
                from runtimes.registry import resolve
                resolve(spec,runtime)
        if key=="baseline":
            require(spec.get("requirements") and spec.get("tasks"),"Empty baseline")
        if key=="policy":
            require(set(load(files[".engineering/policy.yaml"]))<=set(spec),"Incomplete policy")
        if key.startswith("plan-"):
            require(spec.get("checks"),"Missing checks")
        inputs[key]=dict(path=str(path),digest=digest(path.read_bytes()))
    conflicts=[str(p) for p in (dest,private) if p.exists()]
    existing=[]
    for entry in git(src,"ls-tree","-rz",info["revision"]).split("\0"):
        if not entry:
            continue
        meta,path=entry.split("\t",1)
        if path.casefold().split("/")[0] in (".project",".engineering") or meta.startswith("160000"):
            conflicts.append(path)
        elif path in files and meta.startswith("100"):
            existing.append(path)
        elif any(k.casefold()==path.casefold() or k.casefold().startswith(path.casefold()+"/")
                 or path.casefold().startswith(k.casefold()+"/") for k in files):
            conflicts.append(path)
    result=dict(schema=1,id=identifier(project["id"]),name=name,source=info,destination=str(dest),
                profile=profile,workflow=workflow,runtime=runtime,resources=resources,inputs=inputs,
                templates={k:digest(v.read_bytes()) for k,v in files.items()},preserve=existing,
                conflicts=conflicts,manifest=digest(Path(file).read_bytes()))
    result["fingerprint"]=fingerprint(result)
    return result


def status(root):
    path=Path(root)/".project/onboarding.json"
    return json.loads(path.read_text()) if path.is_file() and not path.is_symlink() else None


def onboard(file,expected):
    plan=preview(file)
    require(not plan["conflicts"] and expected==plan["fingerprint"],"Conflict or stale preview")
    dst=Path(plan["destination"])
    private=dst.with_name(dst.name+".private")
    key=private/"owner.key"
    def cli(*args):
        auth=["--owner-key",key] if key.exists() else []
        result=subprocess.run([sys.executable,HOME/"infrafrontier","--root",dst,*auth,*args],capture_output=True)
        require(result.returncode==0,"Initialization failed at "+args[0])
    dst.mkdir(mode=0o700,parents=True)
    created=False
    try:
        private.mkdir(mode=0o700)
        created=True
        for name,ref in plan["inputs"].items():
            raw=Path(ref["path"]).read_bytes()
            require(digest(raw)==ref["digest"],"Input changed")
            (private/name).write_bytes(raw)
        git(dst,"init","-q")
        git(dst,"config","user.name","InfraFrontier")
        git(dst,"config","user.email","coordinator@example.invalid")
        git(dst,"fetch","-q","--no-tags",plan["source"]["repository"],plan["source"]["revision"])
        git(dst,"checkout","-q","--detach",plan["source"]["revision"])
        require(not any((dst/p).is_symlink() for name in plan["templates"]
                        for p in (Path(name),*Path(name).parents)),"Unsafe checkout")
        cli("init",plan["name"])
        (dst/".project/owner.key").rename(key)
        from .identity import migrate
        identity=migrate(dst,["identity"],None)
        migrate(dst,["migrate",identity["fingerprint"]],key)
        cli("bootstrap",plan["profile"])
        lock=dst/".engineering/inputs.lock.yaml"
        hashes=load(lock)
        require(all(hashes[k]==v for k,v in plan["templates"].items() if k not in plan["preserve"]),"Template changed")
        if "policy" in plan["inputs"]:
            name=".engineering/policy.yaml"
            shutil.copyfile(private/"policy",dst/name)
            hashes[name]=plan["inputs"]["policy"]["digest"]
            lock.write_text(yaml.safe_dump(hashes))
        git(dst,"add","-f","--",*hashes,".engineering/inputs.lock.yaml")
        git(dst,"commit","-qm","Install reviewed engineering inputs")
        if "configuration" in plan["inputs"]:
            config=load(private/"configuration")
            if plan["runtime"]:
                config["default_runtime"]=plan["runtime"]
            with os.fdopen(os.open(dst/".project/runtimes.yaml",os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600),"w") as out:
                yaml.safe_dump(config,out)
        with (dst/".project/.gitignore").open("a") as ignore:
            ignore.write("onboarding.json\nruntimes.yaml\nproject.yaml\n")
        if "baseline" in plan["inputs"]:
            cli("baseline",private/"baseline")
            cli("lifecycle","init",plan["workflow"])
        result={k:plan[k] for k in ("id","name","fingerprint","profile","workflow","runtime","resources")}
        result.update(project_id=identity["project_id"],manifest=plan["manifest"],source_revision=plan["source"]["revision"],base=head(dst),managed="baseline" in plan["inputs"])
        (dst/".project/onboarding.json").write_text(json.dumps(result))
        return result
    except BaseException:
        shutil.rmtree(dst)
        if created:
            shutil.rmtree(private)
        raise


def command(root,args):
    match args:
        case ["inspect",src]:
            return inspect(src)
        case ["init-config",src,file]:
            import re
            info=inspect(src)
            slug=re.sub(r"[^a-zA-Z0-9_.-]","-",Path(info["repository"]).name).lstrip(".-_") or "project"
            require(not Path(file).resolve().is_relative_to(Path(info["repository"])),"Write configuration outside source")
            data=dict(version=1,project=dict(id=slug,name=slug,repository=info["repository"],revision="HEAD",profile=info["suggested"][0]),
                      workspace=dict(mode="isolated",destination="managed/"+slug))
            with Path(file).open("x") as out:
                yaml.safe_dump(data,out,sort_keys=False)
            return data
        case ["validate"|"preview",file]:
            result=preview(file)
            if args[0]=="validate":
                require(not result["conflicts"],"Conflicting paths")
            return result
        case ["onboard",file,expected]:
            return onboard(file,expected)
        case ["status"]:
            result=status(root)
            require(result,"No onboarding record")
            return result
    raise ValueError("Use project inspect REPO | init-config REPO FILE | validate FILE | preview FILE | onboard FILE FINGERPRINT | status")
