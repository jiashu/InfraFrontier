"""Committed engineering documents and immutable private snapshots."""
from difflib import unified_diff
import json
from pathlib import Path
import subprocess

from .engineering import digest, git, head, identifier, load
from .model import now, require

TYPES = set("""business-requirement system-requirement requirement functional-requirement
non-functional-requirement srs architecture adr hld lld interface implementation
test-specification test-case integration release""".split())


def records(project):
    registry = project.get("registry", {"schema": 1, "items": {}})
    require(registry["schema"] == 1, "Unsupported registry version")
    return registry["items"]


def get(project, key, revision=None):
    rows = records(project)[key]
    if revision is None:
        return rows[-1]
    require(str(revision).isdigit() and 0 < int(revision) <= len(rows), "Invalid revision")
    return rows[int(revision)-1]


def content(root, row):
    import re
    require(re.fullmatch("[a-f0-9]{64}",row["sha256"]), "Invalid content digest")
    path = root/".project/artifacts"/row["sha256"]
    require(path.resolve() == path and path.is_file(), "Missing snapshot")
    data = path.read_bytes()
    require(digest(data) == row["sha256"], "Modified snapshot")
    return data.decode()


def check_source(root,row):
    if "source_ref" in row:
        require(git(root,"rev-parse",row["source_ref"]+":"+row["source"])==row["blob"], "Document branch changed")
        content(root,row)
        return
    path=root/row["source"]
    require(path.resolve()==path and path.is_file() and digest(path.read_bytes())==row["sha256"]
            and git(root,"rev-parse","HEAD:"+row["source"])==row["blob"], "Source drift: "+row["id"])
    content(root,row)


def verify(root, project, current=False):
    items = records(project)
    for key, rows in items.items():
        identifier(key)
        require(rows, "Empty history")
        for revision, row in enumerate(rows, 1):
            require(row["id"] == key and row["revision"] == revision and row["type"] in TYPES,
                    "Invalid artifact history")
            content(root, row)
            for dep in row["dependencies"]:
                get(project, dep["id"], dep["revision"])
        if current:
            check_source(root,row)
    return {"valid": True, "artifacts": len(items)}


def register(root, project, file, key=None):
    spec = load(file)
    required = {"id", "type", "title", "owner", "source", "revision"}
    require(required <= spec.keys() <= required | {"dependencies", "status", "metadata", "source_ref"},
            "Invalid descriptor fields")
    name = identifier(spec["id"])
    items = records(project)
    require((key is None and name not in items) or (key == name and name in items),
            "Choose register for new IDs or revise for an existing ID")
    history = items.get(name, [])
    require(type(spec["revision"]) is int and spec["revision"] == len(history)+1
            and spec.get("status","draft") == "draft", "Expected next draft revision")
    require(spec["type"] in TYPES and (not history or spec["type"] == history[0]["type"]),
            "Invalid or changed artifact type")
    require(all(isinstance(spec[k],str) and spec[k].strip() for k in ("owner","title","source"))
            and isinstance(spec.get("metadata",{}),dict), "Missing artifact details")
    dependencies = spec.setdefault("dependencies", [])
    require(isinstance(dependencies,list), "Expected dependency list")
    seen = {name}
    for dep in dependencies:
        require(set(dep) == {"id","revision"} and type(dep["revision"]) is int
                and dep["id"] not in seen, "Invalid dependency")
        get(project,dep["id"],dep["revision"])
        seen.add(dep["id"])
    pending = list(seen - {name})
    while pending:
        other = pending.pop()
        for dep in items[other][-1]["dependencies"]:
            require(dep["id"] != name, "Dependency cycle")
            if dep["id"] not in seen:
                pending.append(dep["id"])
                seen.add(dep["id"])
    path = root/spec["source"]
    require(path.is_relative_to(root/"docs") and path.resolve() == path and ("source_ref" in spec or path.is_file())
            and path.suffix == ".md" and spec["source"] == path.relative_to(root).as_posix(),
            "Expected a regular Markdown document under docs/")
    require(all(k == name or rows[-1]["source"] != spec["source"] for k,rows in items.items()),
            "Document already registered")
    commit = head(root)
    if "source_ref" in spec:
        ref = spec["source_ref"]
        require(isinstance(ref,str) and ref.startswith("refs/heads/"),"Choose a local documentation branch")
        git(root,"check-ref-format",ref)
        commit = git(root,"rev-parse","--verify",ref+"^{commit}")
    require(git(root,"ls-tree",commit,"--",":(literal)"+spec["source"]).startswith("100644 "),"Expected regular committed document")
    blob = git(root,"rev-parse",commit+":"+spec["source"])
    proc = subprocess.run(["git","-C",str(root),"cat-file","blob",blob],capture_output=True)
    data = proc.stdout
    require(proc.returncode == 0 and data.decode().strip() and ("source_ref" in spec or path.read_bytes() == data),
            "Commit the exact document before registration")
    spec.update(commit=commit, blob=blob, sha256=digest(data), status="draft", at=now(),
                author=git(root,"log","-1","--format=%an <%ae>",commit,"--",spec["source"]))
    from .specifications import check_document
    check_document(project,spec)
    json.dumps(spec,allow_nan=False)
    directory = root/".project/artifacts"
    require(directory.resolve() == directory, "Invalid artifact storage")
    directory.mkdir(mode=0o700,exist_ok=True)
    target = directory/spec["sha256"]
    if not target.exists():
        with target.open("xb") as stream:
            stream.write(data)
    content(root,spec)
    if history:
        from .reviews import supersede
        from .lineage import hold
        if history[-1]["status"]=="approved" or name in project.get("artifact_holds",{}):
            hold(project,name)
        supersede(project,history[-1])
    items.setdefault(name,[]).append(spec)
    project["registry"] = {"schema":1,"items":items}
    return spec


def command(root, project, args, authorized):
    require(project.get("managed"), "Managed project required")
    items = records(project)
    match args:
        case ["list"]:
            return [rows[-1] for rows in items.values()], False
        case ["show", key]:
            return get(project,key), False
        case ["history", key]:
            return items[key], False
        case ["validate"]:
            return verify(root,project,True), False
        case ["export", key, rev]:
            return content(root,get(project,key,rev)), False
        case ["diff", key, a, b]:
            lines = [content(root,get(project,key,r)).splitlines(True) for r in (a,b)]
            return "".join(unified_diff(*lines,fromfile=key+"@"+a,tofile=key+"@"+b)), False
        case ["migrate", "preview"]:
            return {"target":1,"required":"registry" not in project}, False
    require(authorized, "Owner required")
    require(not any(r["status"]=="authorized" for r in project["releases"].values()),
            "Finish active rollout first")
    if "registry" not in project and args != ["migrate","apply"]:
        raise ValueError("Run artifact migrate preview and apply before first use")
    match args:
        case ["migrate","apply"]:
            if "registry" in project:
                return {"schema":1}, False
            import tempfile
            base = root/".project"
            require((base/"artifacts").resolve() == base/"artifacts", "Invalid storage path")
            (base/"artifacts").mkdir(mode=0o700,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=base/"artifacts",prefix="before-registry-",suffix=".yaml",delete=False) as f:
                f.write((base/"project.yaml").read_bytes())
            project["registry"] = {"schema":1,"items":{}}
            return {"schema":1,"backup":f.name}, True
        case ["submit",key,rev,*names]:
            from .reviews import submit
            return submit(root,project,key,rev,names),True
        case ["register",file]:
            return register(root,project,file), True
        case ["revise",key,file]:
            return register(root,project,file,key), True
        case _:
            raise ValueError("Invalid artifact operation")
