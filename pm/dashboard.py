"""Prepare offline project views and validate owner-reviewed recovery requests."""
import hashlib
import json
from pathlib import Path

from .model import require


def actions(project, state_hash):
    result = {}
    for task, row in project["tasks"].items():
        lease = row.get("lease")
        if not lease:
            continue
        template = dict(version=1,project=state_hash,task=task,lease=lease["id"])
        if row["state"]=="Running":
            result[task] = dict(template,action="recover")
        elif row["state"]=="Paused" and row["attempt"]<row["budget"]["attempts"]:
            saved = row.get("checkpoint",{}).get("snapshot")
            if saved and saved["source_lease"]==lease["id"] and not any(
                    c["state"]=="pending" and task in c["affected"] for c in project["changes"].values()):
                result[task] = dict(template,action="handoff",snapshot=saved["sha256"])
    return result


def recovery(project, path, args, authorized):
    require(authorized and project.get("managed"),"Managed project and owner key required")
    require(len(args)==1,"Provide one reviewed recovery JSON file")
    with Path(args[0]).open("rb") as stream:
        raw = stream.read(32769)
    require(len(raw)<=32768,"Recovery request too large")
    data = json.loads(raw)
    require(isinstance(data,dict) and data.pop("confirmed",None) is True,"Review and confirm recovery first")
    note = data.pop("note",None)
    require(isinstance(note,str) and 0<len(note.strip())<=2000,"Provide a recovery note up to 2000 characters")
    task = data.get("task")
    expected = actions(project,hashlib.sha256(path.read_bytes()).hexdigest()).get(task)
    require(expected and data==expected,"Stale or invalid recovery request. Refresh the dashboard.")
    if expected["action"]=="recover":
        return "recover",[task,note.strip()]
    return "handoff",[task,expected["lease"],note.strip(),expected["snapshot"]]


def enrich(root,project,view,state_hash,refresh):
    view["recovery"] = actions(project,state_hash)
    if refresh:
        from .operations import assess
        from .performance import attempts, summary_by_runtime
        rows = attempts(root,project)
        view["operations"] = assess(root,project)
        view["performance"] = summary_by_runtime(rows)
        view["latest"] = {r["task"]:dict(runtime=r["runtime"],outcome=r["outcome"]) for r in rows}
