"""Read-only, revision-bound lifecycle projections shared by all four views."""
from collections import defaultdict, deque
from contextlib import ExitStack
import fcntl
import hashlib
import os
import stat
import json
from pathlib import Path

import yaml

from . import lifecycle, lineage, operations, verification
from .engineering import git, head
from .model import now, require
from .registry import records
from .reviews import ROLES
from .specifications import KINDS

STAGE = {kind: name for name, kinds in lifecycle.DEFAULTS.items() for kind in kinds}
STAGE.update(dict.fromkeys(KINDS, "requirements"), implementation="implementation", release="integration")
ACTIONS = {
    "requirements": "Reconcile the active baseline with approved requirements",
    "architecture": "Review the architecture, its decisions and requirement coverage",
    "design": "Validate the design package and bind the affected tasks",
    "planning": "Resolve outstanding planning decisions",
    "implementation": "Complete outstanding tasks and independent code review",
    "verification": "Collect current attestations and verify each required check",
    "integration": "Verify the integrated revision and obtain acceptance",
}


def evidence_version(root, project):
    """Include live content and Git inputs that can change outside the state lock."""
    # Open each directory once per pass. Never follow document or object links.
    files, sources, refs = {}, {}, set()
    with ExitStack() as cleanup:
        directories = {}

        def directory(path):
            if path not in directories:
                fd = os.open(path.name if path != root else root,
                             os.O_DIRECTORY | os.O_NOFOLLOW | os.O_RDONLY,
                             dir_fd=directory(path.parent) if path != root else None)
                cleanup.callback(os.close, fd)
                directories[path] = fd
            return directories[path]

        def checksum(path):
            try:
                fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=directory(path.parent))
            except FileNotFoundError:
                return None
            with os.fdopen(fd, "rb") as stream:
                require(stat.S_ISREG(os.fstat(fd).st_mode), "Expected a regular file")
                value = hashlib.sha256()
                for chunk in iter(lambda: stream.read(65536), b""):
                    value.update(chunk)
                return value.hexdigest()

        for key in sorted(set(operations.evidence_ids(project))):
            require(len(key) == 64 and all(c in "0123456789abcdef" for c in key), "Invalid digest")
            files[key] = checksum(root / ".project/artifacts" / key)
        for rows in records(project).values():
            row = rows[-1]
            if row.get("source_ref"):
                refs.add(row["source_ref"])
            else:
                path = root / row["source"]
                require(path.is_relative_to(root / "docs") and ".." not in path.parts, "Invalid source")
                sources[row["source"]] = checksum(path)
    branches = git(root, "for-each-ref", "--format=%(refname) %(objectname)", *sorted(refs)) if refs else ""
    return lifecycle.fingerprint([files, sources, branches])


def evaluate(root, authorize=None):
    """Use the caller's local filesystem authority or recheck a live console session."""
    root = Path(root).resolve()
    directory = root / ".project"
    state = directory / "project.yaml"
    lock = directory / ".lock"
    require(directory.resolve() == directory and not state.is_symlink() and not lock.is_symlink(),
            "Invalid coordinator files")
    loader = getattr(yaml, "CSafeLoader", yaml.SafeLoader)
    with lock.open("rb") as stream:
        def read():
            fcntl.flock(stream, fcntl.LOCK_SH)
            try:
                return state.read_bytes(), head(root)
            finally:
                fcntl.flock(stream, fcntl.LOCK_UN)

        def parse(raw):
            p = yaml.load(raw, Loader=loader)
            require(p.get("managed") and p.get("project_id") and p.get("lifecycle"),
                    "An identified managed lifecycle is required")
            return p

        identity = None
        for _ in range(2):
            raw, revision = read()
            p = parse(raw)
            if identity is None:
                identity = p["project_id"]
            require(identity == p["project_id"], "Project changed")
            viewer = authorize(p) if authorize else None
            proof = evidence_version(root, p)
            result = project_view(root, p, viewer)
            current = evidence_version(root, p)
            after, latest = read()
            if raw != after:
                if authorize:
                    authorize(parse(after))
                continue
            if authorize:
                authorize(p)
            if current == proof and latest == revision:
                result["snapshot"] = dict(project_id=identity, baseline=p["base"], head=revision,
                                          state_sha256=hashlib.sha256(raw).hexdigest(), evidence_sha256=proof,
                                          generated_at=now())
                return result
    raise ValueError("Snapshot changed twice. Retry the request.")


def reference(p, node, revision=None):
    history = records(p).get(node)
    if not history:
        kind, sep, key = node.partition(":")
        return dict(project_id=p["project_id"], kind=kind if sep else "requirement",
                    id=key if sep else node)
    row = history[-1] if revision is None else history[revision - 1]
    ref = dict(project_id=p["project_id"], kind=row["type"], id=node, revision=row["revision"])
    if row.get("review"):
        ref["review_id"] = row["review"]
    return ref


def impacts(p):
    """Trace only affected paths. Never mark an unrelated sibling as stale."""
    docs = records(p)
    edges = defaultdict(set)
    for edge in lineage.graph(p):
        if edge["relation"] != "supersedes":
            edges[edge["source"]].add(edge["target"])
    # Invalidation events name the original cause, not a direct graph edge.
    # Only version mismatches seed paths; downstream status is read during BFS.
    seeds = defaultdict(dict)
    for key, rows in docs.items():
        row = rows[-1]
        for dep in row["dependencies"]:
            if docs[dep["id"]][-1]["revision"] != dep["revision"]:
                seeds[dep["id"]][key] = dep["revision"]
    pending = set(p.get("artifact_holds", {}))
    pending.update(c["requirement"] for c in p["changes"].values() if c["state"] == "pending")
    # A directly changed requirement also affects tasks bound to the former
    # baseline, even when the design was already revised.
    for task, data in p["tasks"].items():
        for req, previous in (data.get("lease") or {}).get("inputs", {}).items():
            if req in docs and docs[req][-1]["revision"] != previous:
                seeds[req]["task:" + task] = previous
    for source in sorted(pending | seeds.keys()):
        starts = edges[source] | seeds[source].keys() if source in pending else seeds[source]
        queue = deque((source, key) for key in sorted(starts))
        seen = {source}
        while queue:
            path = queue.popleft()
            key = path[-1]
            if key in seen:
                continue
            seen.add(key)
            refs = [reference(p, part) for part in path]
            stale = key in seeds[source] or (key in docs and docs[key][-1]["status"] == "invalidated")
            item = dict(source=refs[0], target=refs[-1], path=refs,
                        status="stale" if stale else "pending_review")
            previous = seeds[source].get(path[1])
            if previous:
                item["previous"] = reference(p, source, previous)
            yield item
            queue.extend((*path, part) for part in sorted(edges[key]) if part not in seen)


def reviews(p, gates, viewer):
    comments, approvals, blockers = [], [], []
    for key, rows in sorted(records(p).items()):
        row = rows[-1]
        stage = STAGE[row["type"]]
        review = p.get("reviews", {}).get(row.get("review"), {})
        ref = reference(p, key)
        for cid, comment in sorted(review.get("comments", {}).items()):
            if not comment["resolved"]:
                comments.append(dict(id=cid, blocking=comment.get("blocking", False), ref=ref))
        if stage not in gates or row["status"] == "approved":
            continue
        role = next((name for name, kinds in ROLES.items() if row["type"] in kinds), "owner")
        missing = sorted(set(review.get("reviewers", [])) - set(review.get("approvals", [])))
        for name in missing or [None]:
            revise = row["status"] in ("draft", "invalidated", "changes-requested", "rejected")
            approvals.append(dict(ref=ref, role=role))
            # Match the role of the current document. Omit a restricted assignee
            # rather than reporting an unassigned task.
            visible = not viewer or p["actors"][viewer]["role"] == role
            assignment = dict(assignee=row["owner"] if revise else name) if visible else {}
            blockers.append(dict(stage=stage, gate="approval", expected="approved",
                                 actual=row["status"], refs=[ref], role="author" if revise else role,
                                 **assignment,
                                 action="Prepare and submit the current revision" if revise else
                                        "Resolve blocking comments and review this revision"))
    return comments, approvals, blockers


def project_view(root, p, viewer=None):
    flow = p["lifecycle"]["profile"]
    gates = lifecycle.gates(root, p)
    report = verification.report(root, p)
    coverage = dict(report["coverage"], status="complete" if report["ready"] else
                    "incomplete" if report["coverage"]["required"] else "unknown")
    defects = [dict(id=key, status=state, refs=[reference(p, key)])
               for key, state in sorted(report["cases"].items()) if state == "failed"]
    comments, approvals, blockers = reviews(p, gates, viewer)
    impact = list(impacts(p))
    # An active task is more useful to its owner than a single aggregate
    # "outstanding tasks" message. No control path consults this projection.
    if gates["implementation"].get("reason") == "Outstanding tasks":
        for key, task in sorted(p["tasks"].items()):
            if task["state"] == "Done":
                continue
            state = task["state"]
            role, action = {
                "Verification": ("ci", "Collect checks and attest the candidate"),
                "Review": ("review", "Independently review the candidate"),
                "Paused": ("owner", "Inspect the checkpoint and authorize recovery"),
            }.get(state, ("implementer", "Complete assigned work and submit the candidate"))
            assignment = {}
            if not viewer or p["actors"][viewer]["role"] == role:
                assignment["assignee"] = task["owner"] if role == "implementer" else None
            blockers.append(dict(stage="implementation", gate="task", expected="Done",
                                 actual=state, role=role, action=action,
                                 refs=[reference(p, "task:" + key)], **assignment))
    stages = []
    for stage, gate in gates.items():
        status = gate["status"]
        stages.append(dict(id=stage, status=status))
        if status == "complete":
            continue
        reason = gate.get("reason", "Awaiting authorization")
        if reason.startswith("Waiting for ") or reason == "Outstanding tasks":
            continue
        if reason.startswith("Approval required for ") and any(
                reason == "Approval required for " + b["refs"][0]["id"]
                for b in blockers if b["gate"] == "approval"):
            continue
        action = ACTIONS[stage]
        if status == "ready":
            action = "Authorize advancement of " + stage
        elif reason == "Resolve open changes":
            action = "Resolve pending changes and review affected revisions"
        elif reason.startswith("Missing ") and reason[8:] in STAGE:
            action = "Submit the required " + reason[8:]
        elif reason not in ("Awaiting authorization", "Resolve decisions", "Incomplete verification",
                             "CI integration required", "Pending artifact change", "Open changes",
                             "Required reviewer role absent"):
            # A failed source check can include paths or Git diagnostics.
            reason = "Evidence unavailable or inconsistent"
            stages[-1]["status"] = "unknown"
        blockers.append(dict(stage=stage, gate="lifecycle", actual=reason, expected="complete",
                             role="owner", assignee=None, action=action, refs=[]))
    order = {name: i for i, name in enumerate(gates)}
    blockers.sort(key=lambda b: order[b["stage"]])
    integrated = stages[order["integration"]]["status"]
    return dict(schema="readiness@1", workflow=flow["name"], stages=stages, blockers=blockers,
                approvals=approvals, comments=comments, impact=impact, coverage=coverage, defects=defects,
                integration=dict(ready=None if integrated == "unknown" else integrated in ("ready", "complete"),
                                 accepted=None if integrated == "unknown" else integrated == "complete"),
                production=dict(status="unknown"))


def command(root, args):
    from .render import export_readiness
    require(not args or (len(args) == 2 and args[0] == "export"),
            "Use lifecycle readiness [export FILE]")
    try:
        view = evaluate(root)
        if args:
            export_readiness(root, view, Path(args[1]))
            view = {"file": args[1]}
        print(json.dumps(view, indent=2, ensure_ascii=False))
    except (ValueError, KeyError, IndexError, TypeError, AttributeError, OSError, yaml.YAMLError) as exc:
        raise ValueError("Readiness unavailable. Check lifecycle, identity, snapshot and destination.") from exc
