"""File-based handoff to an independent deployment controller."""
import re
from .model import require
from .proposals import fingerprint


def validate_target(target):
    require(isinstance(target,dict) and target.keys()=={"environment","artifact"}
            and re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9._-]*",target["environment"])
            and re.fullmatch("sha256:[a-f0-9]{64}",target["artifact"]),
            "Expected a named environment and immutable sha256 artifact")


def payload(tag,record):
    require(record["status"]=="authorized","Inactive deployment")
    plan = record["plan"]
    validate_target(plan.get("deployment"))
    request = dict(version=1,tag=tag,revision=plan["revision"],deployment=plan["deployment"],
                   authorized_at=record["at"],monitor=plan["monitor"],stop=plan["stop"],rollback=plan["rollback"],
                   evidence=fingerprint(record["integration"]))
    return dict(request=request,request_id=fingerprint(request))


def export(root,project,tag):
    from .operations import verify_release
    record = project["releases"][tag]
    require(record["integration"]==project.get("integration"),"Integration changed")
    verify_release(root,project,active_tag=tag)
    return payload(tag,record)


def receipt(root,project,tag,data):
    record = project["releases"][tag]
    require(data.keys()=={"request_id","status","observation","run_id"} and
            data["status"] in ("closed","rolled_back") and
            all(isinstance(data[k],str) and 0<len(data[k].strip())<=2000 for k in ("observation","run_id")),
            "Invalid deployment receipt")
    expected = export(root,project,tag) if data["status"]=="closed" else payload(tag,record)
    require(data["request_id"]==expected["request_id"],"Wrong deployment request")
    return data
