"""Read-only operational snapshot. Local gates never assert external deployment safety."""
from collections import Counter
from datetime import datetime, timezone
import json
from pathlib import Path
import re
from .model import require, snapshot, validate


def delta(root, before, after):
    """Map each changed path to its exact old and new (mode, object) pair."""
    from .engineering import git
    raw = git(root,"diff","--raw","--no-abbrev","--no-renames","--no-ext-diff",
              "--ignore-submodules=none","-z",before,after,"--")
    parts = raw.split("\0")
    require(len(parts)%2==1 and not parts[-1],"Malformed Git change list")
    changes = {}
    for header,path in zip(parts[::2],parts[1::2]):
        old_mode,mode,old_id,oid,_ = header[1:].split()
        changes[path] = ((old_mode,old_id),(mode,oid))
    return changes


def reviewed_tree(root, project, revision):
    """Compose approved diffs in dependency order. Reject unresolved parallel edits."""
    changes = {}
    for key in validate(project):
        task = project["tasks"][key]
        for path,(before,after) in delta(root,task["lease"]["input_commit"],task["revision"]).items():
            if path in changes:
                original,current = changes[path]
                require(current in (before,after), "Conflicting reviewed edits to "+path)
                changes[path] = (original,after)
            else:
                changes[path] = (before,after)
    expected = {path:pair for path,pair in changes.items() if pair[0]!=pair[1]}
    require(delta(root,project["base"],revision)==expected,
            "Integrated tree differs from reviewed file contents or modes")


def evidence_ids(project):
    from .registry import records
    for history in records(project).values():
        for row in history:
            yield row["sha256"]
    for task in project["tasks"].values():
        yield from task["evidence"].values()
    for manifest in (project.get("integration") or {}).get("manifest",{}).get("tasks",{}).values():
        for info in manifest["checks"].values():
            yield info["sha256"]


def archive_valid(root, key):
    from .engineering import digest
    if not isinstance(key,str) or not re.fullmatch("[0-9a-f]{64}",key):
        return False
    path = root/".project/artifacts"/key
    try:
        return path.resolve()==path and path.is_file() and digest(path.read_bytes())==key
    except (OSError,RuntimeError):
        return False


def verify_release(root, project, active_tag=None):
    """Recheck the immutable inputs of an existing integration. Never authorize a rollout."""
    from .registry import verify
    verify(root,project)
    from .engineering import head, refs
    record = project.get("integration")
    require(project.get("managed") and record,"No current integrated evidence")
    require(head(root)==record["revision"],"Integrated revision changed")
    require(not any(r["status"]=="authorized" and tag!=active_tag for tag,r in project["releases"].items()),"Another rollout is active")
    require(not project.get("artifact_holds"),"Pending artifact change")
    require(not any(c["state"]=="pending" for c in project["changes"].values()),"Open changes")
    require(set(record["manifest"]["tasks"])==set(project["tasks"]),"Incomplete integration record")
    for task in project["tasks"].values():
        require(task["state"]=="Done" and task["lease"]["inputs"]==refs(project,task),
                "Unaccepted or stale task")
        if project.get("github"):
            proof = task["attestation"].get("github")
            require(proof and proof["policy"]==project["github"] and proof["lease"]==task["lease"]["id"]
                    and proof["pr"]["revision"]==task["revision"],"Stale GitHub evidence")
    reviewed_tree(root,project,record["revision"])
    require(all(archive_valid(root,key) for key in set(evidence_ids(project))),"Corrupt release evidence")


def attempt_counts(root):
    stats = Counter()
    folder = root/".project/artifacts/runtimes"
    for path in folder.glob("*.jsonl"):
        try:
            if path.is_symlink() or not path.is_file():
                raise ValueError("Expected a local log")
            last = None
            with path.open("rb") as stream:
                for line in stream:
                    if not line.endswith(b"\n"):
                        last = None
                        break
                    item = json.loads(line)
                    require(item["lease"]==path.stem,"Wrong attempt log")
                    last = item["event"]
            status = {"handoff":"handed_off","stopped":"stopped"}.get(last,"unfinished")
        except (OSError,ValueError,KeyError,TypeError):
            status = "unreadable"
        stats[status] += 1
    return {k:stats[k] for k in ("handed_off","stopped","unfinished","unreadable")}


def assess(root, project):
    root = root.resolve()
    view = snapshot(project)
    now = datetime.now(timezone.utc)
    active = [t for t in project["tasks"].values() if t["state"]=="Running" and t.get("lease")]
    expired = sum(datetime.fromisoformat(t["lease"]["expires"])<=now for t in active)
    states = Counter(t["status"] for t in view["tasks"].values())
    managed = project.get("managed",False)
    actors = {v["role"] for v in project.get("actors",{}).values()}
    missing = sorted({"ci","review","release"}-actors) if managed else []
    attempts = attempt_counts(root)
    ids = set(evidence_ids(project)) if managed else set()
    damaged = sum(not archive_valid(root,key) for key in ids)
    faults = []
    if expired:
        faults.append("expired_leases")
    if damaged:
        faults.append("invalid_evidence")
    if attempts["unreadable"]:
        faults.append("unreadable_logs")
    if missing:
        faults.append("missing_roles")
    if (root/".project").stat().st_mode & 0o077:
        faults.append("shared_project_directory")
    try:
        verify_release(root,project)
        gate = dict(ready=True,reason="Integrated revision and archives verified locally")
    except (OSError,ValueError,KeyError,TypeError) as error:
        gate = dict(ready=False,reason=str(error))
    return dict(generated=view["generated"],version=view["version"],healthy=not faults,managed=managed,
                faults=faults,missing_roles=missing,tasks=dict(states),active_leases=len(active),
                expired_leases=expired,attempts=attempts,archived_objects=len(ids),invalid_objects=damaged,
                devices_reserved=sum(len(t["lease"].get("devices",[])) for t in active),
                release_check=gate)


def metrics(report):
    values = {k:int(report[k]) for k in ("healthy","managed","active_leases","expired_leases",
              "archived_objects","invalid_objects","devices_reserved")}
    values["release_ready"] = int(report["release_check"]["ready"])
    lines = []
    for key,value in values.items():
        lines.extend([f"# TYPE infrafrontier_{key} gauge",f"infrafrontier_{key} {value}"])
    for key,labels in (("tasks",("Backlog","Ready","Blocked","Running","Paused","Verification","Review","Done","Cancelled")),
                       ("attempts",("handed_off","stopped","unfinished","unreadable"))):
        lines.append(f"# TYPE infrafrontier_{key} gauge")
        for label in labels:
            lines.append(f'infrafrontier_{key}{{state="{label}"}} {report[key].get(label,0)}')
    return "\n".join(lines)
