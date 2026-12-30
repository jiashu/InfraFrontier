"""Stable coordinator identity and explicit migration for existing projects."""
import fcntl
import secrets
import yaml
from .model import require,now
from .engineering import digest,load,owner
from .render import save


def check(project,manifest):
    require(isinstance(manifest,dict),"Expected project evidence")
    if project.get("bound_evidence") or "project_id" in manifest:
        require(project.get("project_id") and project["project_id"]==manifest.get("project_id"),
                "Evidence belongs to another project or lacks project_id")


def migrate(root,args,key):
    directory=root.resolve()/".project"
    path=directory/"project.yaml"
    require(directory.resolve()==directory and not path.is_symlink()
            and not (directory/".lock").is_symlink(),"Invalid coordinator paths")
    with (directory/".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        p=load(path)
        result=dict(project_id=p.get("project_id"),bound_evidence=p.get("bound_evidence",False),
                    fingerprint=digest(path.read_bytes()),name=p["name"])
        if args==["identity"]:
            return result
        require(len(args)==2 and args[0]=="migrate" and owner(p,key),"Use owner key and migrate FINGERPRINT")
        require(not result["bound_evidence"] and args[1]==result["fingerprint"],"Already migrated or stale preview")
        require(not any(t["state"] in ("Running","Paused","Verification") for t in p["tasks"].values()),
                "Finish active work before migration")
        p.setdefault("project_id",secrets.token_hex(16))
        p.update(bound_evidence=True,identity_migration=dict(at=now(),previous=result["fingerprint"]))
        save(path,yaml.safe_dump(p,sort_keys=False,allow_unicode=True))
        return dict(project_id=p["project_id"],bound_evidence=True,previous=result["fingerprint"])
