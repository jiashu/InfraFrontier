"""Read-only recovery advice. A missing terminal record is not proof that work stopped."""
from datetime import datetime, timezone
from pathlib import Path
from pm.engineering import git, head
from pm.model import require
from .supervisor import inspect


def diagnose(root, task, snapshot):
    require(task in snapshot["tasks"], "Unknown task")
    row = snapshot["tasks"][task]
    lease = row.get("lease")
    result = dict(task=task, state=row["state"], status=row["status"])
    saved = row.get("checkpoint",{}).get("snapshot")
    if saved and lease and saved["source_lease"]==lease["id"]:
        result["snapshot"] = {k:saved[k] for k in ("at","paths","sha256")}
    if row.get("pending_handoff"):
        result["pending_handoff"] = row["pending_handoff"]["sha256"]
    if not lease:
        return dict(result, action="No current lease")
    if "node" in lease:
        result["placement"] = {k:lease[k] for k in ("node","slot","devices")}
    path = Path(lease["path"])
    events = next((attempt for attempt in inspect(root,task)
                   if attempt[0]["lease"] == lease["id"]), [])
    details = {e["event"]:e["details"] for e in events}
    execution = details.get("execution", {})
    session = details.get("session", {})
    expired = datetime.fromisoformat(lease["expires"]) <= datetime.now(timezone.utc)
    versions = {key:snapshot["trace"][key]["revision"] for key in row["requirements"]}
    result.update(lease=lease["id"], worktree=str(path), expired=expired,
                  session=session.get("session"), runtime=events[0]["runtime"] if events else None,
                  last_event=events[-1]["event"] if events else None, execution=execution,
                  inputs_current=versions == lease["inputs"] and head(root) == lease["base"])
    result["checkout"] = "unavailable"
    if path.is_dir():
        try:
            if Path(git(path,"rev-parse","--show-toplevel")).resolve() == path.resolve():
                result.update(checkout=head(path), dirty=bool(git(path,"status","--porcelain")))
        except ValueError:
            pass
    if row["state"] != "Running":
        action = "Use the managed task status for the next gate"
    elif expired or not result["inputs_current"] or "stopped" in details or result["checkout"]=="unavailable":
        action = "Inspect side effects and confirm the worker stopped before owner recovery"
    elif details.get("handoff",{}).get("status") == "owner handoff":
        action = "Owner must inspect edits and commit before finishing"
    else:
        action = "Check worker liveness before taking action"
    return dict(result, action=action)
