"""Private recovery capsule for the current integrated revision and its evidence."""
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .engineering import git, load
from .model import require
from .operations import verify_release, evidence_ids


def checksum(path):
    require(path.is_file() and not path.is_symlink(),"Expected regular archive file")
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda:stream.read(1024*1024),b""):
            value.update(chunk)
    return value.hexdigest()


def git_stream(root,args,**kwargs):
    env = {k:v for k,v in os.environ.items() if not k.startswith("GIT_")}
    proc = subprocess.run(["git","-C",str(root),*args],env=env,stderr=subprocess.PIPE,**kwargs)
    require(proc.returncode==0,"Git archive operation failed")


def backup(root,project,destination):
    verify_release(root,project)
    folder = Path(destination).resolve()
    require(not folder.is_relative_to(root),"Choose a new directory outside the project")
    folder.mkdir(mode=0o700,exist_ok=False)
    shutil.copyfile(root/".project/project.yaml",folder/"project.yaml")
    keys = set(evidence_ids(project))
    for key in keys:
        shutil.copyfile(root/".project/artifacts"/key,folder/key)
    revision = project["integration"]["revision"]
    from .registry import records
    commits = {project["base"],revision}
    commits.update(r["commit"] for rows in records(project).values() for r in rows)
    for task in project["tasks"].values():
        commits.update([task["lease"]["input_commit"],task["revision"]])
    require(all(re.fullmatch("[a-f0-9]{40}|[a-f0-9]{64}",v) for v in commits),"Invalid commit")
    with (folder/"objects.pack").open("xb") as stream:
        git_stream(root,["pack-objects","--stdout","--revs"],stdout=stream,
                   input=("\n".join(sorted(commits))+"\n").encode())
    manifest = dict(version=1,project_id=project.get("project_id"),revision=revision,format=git(root,"rev-parse","--show-object-format"),
                    files={file.name:checksum(file) for file in sorted(folder.iterdir())})
    path = folder/"manifest.json"
    path.write_text(json.dumps(manifest,sort_keys=True))
    return dict(revision=revision,manifest_sha256=checksum(path),objects=len(keys))


def drill(source,expected):
    folder = Path(source).resolve()
    path = folder/"manifest.json"
    require(checksum(path)==expected,"Wrong archive manifest")
    manifest = load(path)
    require(manifest["version"]==1 and manifest["format"] in ("sha1","sha256"),"Invalid format")
    files = manifest["files"]
    require({"project.yaml","objects.pack"}<=files.keys(),"Incomplete archive")
    for name,value in files.items():
        require(name in ("project.yaml","objects.pack") or re.fullmatch("[a-f0-9]{64}",name),"Invalid archive entry")
        require(checksum(folder/name)==value,"Damaged archive entry")
    project = load(folder/"project.yaml")
    require(manifest.get("project_id")==project.get("project_id"),"Archive project mismatch")
    keys = set(evidence_ids(project))
    require(keys==files.keys()-{"project.yaml","objects.pack"},"Evidence list differs")
    revision = project["integration"]["revision"]
    require(revision==manifest["revision"] and re.fullmatch("[a-f0-9]{40}|[a-f0-9]{64}",revision),
            "Invalid archived revision")
    require(not any(k in os.environ for k in ("GIT_DIR","GIT_WORK_TREE","GIT_OBJECT_DIRECTORY",
            "GIT_ALTERNATE_OBJECT_DIRECTORIES","GIT_COMMON_DIR")),"Run outside a Git override environment")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        git_stream(root,["init","-q","--bare","--object-format="+manifest["format"]])
        with (folder/"objects.pack").open("rb") as stream:
            git_stream(root,["index-pack","--stdin","--strict"],stdin=stream,stdout=subprocess.PIPE)
        git_stream(root,["update-ref","HEAD",revision])
        artifacts = root/".project/artifacts"
        artifacts.mkdir(parents=True)
        for key in keys:
            shutil.copyfile(folder/key,artifacts/key)
        verify_release(root,project)
    return dict(verified=True,project_id=project.get("project_id"),revision=revision,objects=len(keys))
