"""Trusted test runner for pre-reviewed check plans. No evaluation of issue text."""
import ast
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import os
import uuid
from .model import require
from .validators import from_artifact
from .engineering import git, head, load, identifier
from .render import save


def architecture(root, policy, revision):
    paths=git(root,"ls-tree","-r","--name-only","-z",revision).split("\0")
    violations=[]
    for path in paths:
        if not path.endswith(".py"):
            continue
        banned={module for prefix,modules in policy.get("forbidden_imports",{}).items()
                if path.startswith(prefix) for module in modules}
        if not banned:
            continue
        module=ast.parse(git(root,"show",revision+":"+path),filename=path)
        for node in ast.walk(module):
            if isinstance(node,ast.Import):
                names=[a.name for a in node.names]
            elif isinstance(node,ast.ImportFrom):
                names=[node.module or ""]+[(node.module+"." if node.module else "")+a.name for a in node.names]
            else:
                continue
            if any(m in name.split(".") for name in names for m in banned):
                violations.append(f"{path}:{node.lineno}")
    require(not violations,"Architecture violations: "+", ".join(violations))


def collect(directory,plan_path,out_path,environment=None,coordinator=None):
    directory=Path(directory).resolve()
    out=Path(out_path).resolve()
    require(not out.is_relative_to(directory),"Store evidence outside the tested checkout")
    require(not out.exists(),"Select a new manifest path")
    plan=load(plan_path)
    if environment:
        expected="hardware" if environment=="hardware-test" else environment
        require(any(c["environment"]==expected for c in plan["checks"].values()),"Missing "+expected+" check")
    require(plan["checks"],"Empty check plan")
    sha=head(directory)
    require(plan["revision"]==sha and not git(directory,"status","--porcelain"),"Expected clean tested revision")
    identity=None
    if coordinator:
        state=Path(coordinator)/".project/project.yaml"
        if state.exists():
            identity=load(state).get("project_id")
    common=Path(git(directory,"rev-parse","--path-format=absolute","--git-common-dir")).resolve()
    local=common.parent/".project/project.yaml"
    if local.is_file():
        origin=load(local).get("project_id")
        require(not origin or not identity or origin==identity,"Test checkout belongs to another project")
        identity=identity or origin
    results={}
    out.parent.mkdir(parents=True,exist_ok=True)
    env={k:v for k,v in os.environ.items() if k in ("PATH","LANG","TMPDIR","VIRTUAL_ENV")}
    env["PYTHONDONTWRITEBYTECODE"]="1"
    for name,info in plan["checks"].items():
        identifier(name)
        argv=info["argv"]
        require(isinstance(argv,list) and argv and all(isinstance(a,str) for a in argv),"Provide an argument array")
        run=uuid.uuid4().hex
        path=out.parent/(run+".log")
        with os.fdopen(os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600),"wb") as log:
            log.write((json.dumps(dict(project_id=identity,revision=sha,argv=argv,run=run,check=name))+"\n").encode())
            log.flush()
            proc=subprocess.run(argv,cwd=directory,stdout=log,stderr=subprocess.STDOUT,
                                env=env,timeout=int(info.get("seconds",300)))
        require(proc.returncode==0,"Check failed: "+str(path))
        require(head(directory)==sha and not git(directory,"status","--porcelain"),"Check mutated the checkout")
        if "validator" in info:
            measured = from_artifact(path.read_bytes(),info["validator"],info["environment"],sha,run,name)
            info.update(measured)
        results[name]=dict(info,run=run,artifact=str(path),result="pass",sha256=hashlib.sha256(path.read_bytes()).hexdigest())
    data=dict(revision=sha,requirements=plan["requirements"],checks=results)
    if identity:
        data["project_id"]=identity
    save(out,json.dumps(data,indent=2))
    return data
