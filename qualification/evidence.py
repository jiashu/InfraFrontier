"""Read-only assessment of the active managed cycle."""
from pm import lifecycle, registry, verification, lineage, operations
from pm.archive import checksum, drill
from pm.engineering import head
from pm.model import require


def assess(root,p,archive=None,digest=None):
    require(p.get("managed"),"Import a baseline first")
    registry.verify(root,p,True)
    integration=p.get("integration")
    state=root/".project/project.yaml"
    stages=lifecycle.gates(root,p) if p.get("lifecycle") else {}
    pending=[key for key,row in stages.items() if row["status"]!="complete"]
    health=operations.assess(root,p)
    tests=verification.report(root,p)
    gaps=lineage.gaps(p)
    recovery=None
    if archive:
        replay=drill(archive,digest)
        recovery=bool(integration and replay["revision"]==integration["revision"]
                      and checksum(archive/"project.yaml")==checksum(state))
    approvals=[]
    for rows in registry.records(p).values():
        doc=rows[-1]
        review=p.get("reviews",{}).get(doc.get("review"))
        if not (review and doc["status"]==review["status"]=="approved"
                and review["revision"]==doc["revision"] and review["sha256"]==doc["sha256"]
                and set(review["reviewers"])==set(review["approvals"])):
            approvals.append(doc["id"])
    changes=[e for review in p.get("reviews",{}).values() for e in review["events"]
             if e["action"]=="invalidated"]
    evidence=dict(artifact_integrity=True,required_reviews=bool(registry.records(p)) and not approvals,
                  traceability=not gaps,verification_coverage=tests["ready"],
                  lifecycle=bool(stages) and not pending,health=health["healthy"],
                  integration=health["release_check"]["ready"],recovery=recovery,
                  code_review=all(t["state"]=="Done" and bool(t.get("reviewer")) for t in p["tasks"].values()),
                  change_rehearsal=bool(changes),release=any(r["status"]=="closed" and
                  r["integration"]==integration for r in p["releases"].values()))
    return dict(project=dict(id=p.get("project_id",p["name"]),name=p["name"],revision=head(root),
                             profile=p["profile"].get("component"),workflow=p.get("lifecycle",{}).get("profile",{}).get("name")),
                state_sha256=checksum(state),stages=stages,remaining=pending,missing_approvals=approvals,
                trace_gaps=gaps,coverage=tests["coverage"],evidence=evidence,
                evidence_complete=all(evidence.values()),human_signoff="external confirmation required")
