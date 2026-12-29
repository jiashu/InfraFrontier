"""Owner-reviewed work products, separate from provider sessions and CI evidence."""
import os
from pathlib import Path
import subprocess
import tempfile
from .actions import apply
from .engineering import digest, git, head, held, refs, validate_paths
from .model import now, require


def fingerprint(p, task):
    return dict(base=p["base"], requirements=refs(p,task),
                dependencies={i:p["tasks"][i]["revision"] for i in task["deps"]},
                decisions={i:p["decisions"][i]["revision"] for i in task["decisions"]},
                paths=sorted(task["paths"]))


def snapshot_patch(directory, base, p, task):
    """Capture final file contents without modifying the worker's index."""
    require(Path(git(directory,"rev-parse","--show-toplevel")).resolve()==directory.resolve(),
            "Missing worktree")
    git(directory,"merge-base","--is-ancestor",base,head(directory))
    require(not git(directory,"ls-files","-u"), "Resolve merge conflicts before handoff")
    with tempfile.TemporaryDirectory() as tmp:
        env = dict(os.environ,GIT_INDEX_FILE=str(Path(tmp)/"index"))

        def run(*args):
            proc = subprocess.run(["git","-C",str(directory),*args],env=env,capture_output=True)
            require(proc.returncode==0, "Could not prepare handoff")
            return proc.stdout

        run("read-tree","HEAD")
        # Reject unapproved paths before indexing new files in the shared object store.
        tracked = run("diff","--name-only","--no-renames","-z",base)
        untracked = run("ls-files","--others","--exclude-standard","-z")
        names = set((tracked+untracked).decode().split("\0"))-{""}
        if names:
            validate_paths(p,task,names)
        run("add","--all","--", ".")
        flags = ("diff","--cached","--no-renames","--no-ext-diff","--no-textconv")
        names = run(*flags,"--name-only","-z",base).decode().split("\0")
        paths = sorted(set(names)-{""})
        if not paths:
            return [], b""
        validate_paths(p,task,paths)
        for line in run(*flags,"--raw",base).splitlines():
            require(line.split()[1] in (b"000000",b"100644",b"100755"),
                    "Only regular files and deletions can be handed off")
        patch = run(*flags,"--binary","--full-index","--src-prefix=a/","--dst-prefix=b/",base)
        return paths, patch


def capture(root,p,t,periodic=False):
    lease = t["lease"]
    directory = Path(lease["path"])
    paths, patch = snapshot_patch(directory,lease["input_commit"],p,t)
    sha = digest(patch)
    if periodic:
        previous = t.get("checkpoint",{}).get("snapshot")
        if not paths or (previous and previous["source_lease"]==lease["id"] and previous["sha256"]==sha):
            return None
    record = dict(at=now(), source_lease=lease["id"], attempt=t["attempt"],
                  inputs=fingerprint(p,t), input_tree=git(root,"rev-parse",lease["input_commit"]+"^{tree}"),
                  paths=paths, sha256=sha)
    folder = root/".project/artifacts/handoffs"
    folder.mkdir(mode=0o700,parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=folder,delete=False) as stream:
        stream.write(patch)
    os.replace(stream.name,folder/record["sha256"])
    return record


def handoff(root, p, task_id, lease_id, note, checkpoint=None):
    t = p["tasks"][task_id]
    require(t["state"] in ("Paused","Verification","Review"), "Recover a stopped worker or select a candidate")
    lease = t["lease"]
    require(lease["id"]==lease_id and not held(p,task_id), "Stale lease or pending change")
    require(head(root)==p["base"]==lease["base"] and lease["inputs"]==refs(p,t), "Changed inputs")
    require(t["attempt"]<t["budget"]["attempts"], "Attempt budget exhausted")
    require(0<len(note.strip())<=2000, "Provide a handoff note up to 2000 characters")
    directory = Path(lease["path"])
    if t["state"]!="Paused":
        require(head(directory)==t["revision"] and not git(directory,"status","--porcelain"),
                "Inspect the exact submitted revision before returning it for repair")
    if checkpoint is None:
        record = capture(root,p,t)
    else:
        saved = t.get("checkpoint",{}).get("snapshot")
        require(t["state"]=="Paused" and saved and saved["source_lease"]==lease_id and
                saved["sha256"]==checkpoint, "Select the current lease's saved snapshot")
        read_patch(root,p,t,saved)
        record = dict(saved)
    record.update(note=note.strip(),approved_at=now())
    if t["state"]=="Paused":
        apply(p,"resume",task_id,record["note"],True)
    else:
        apply(p,"reject",task_id,record["note"],True)
    t["pending_handoff"] = record
    return record


def read_patch(root, p, task, info):
    require(info["inputs"]==fingerprint(p,task),"Handoff inputs changed")
    data = (root/".project/artifacts/handoffs"/info["sha256"]).read_bytes()
    require(digest(data)==info["sha256"],"Corrupt handoff")
    if info["paths"]:
        validate_paths(p,task,info["paths"])
    return data


def restore(directory, task, patch):
    info = task.pop("pending_handoff")
    require(git(directory,"rev-parse","HEAD^{tree}")==info["input_tree"],"Handoff tree mismatch")
    if patch:
        proc = subprocess.run(["git","-C",str(directory),"apply","--index","--whitespace=nowarn","-"],
                              input=patch,capture_output=True)
        require(proc.returncode==0,"Cannot apply reviewed handoff")
        paths = git(directory,"diff","--cached","--no-renames","--name-only","-z").split("\0")
        require(sorted(filter(None,paths))==info["paths"],"Unexpected restored paths")
    task["handoff"] = info
