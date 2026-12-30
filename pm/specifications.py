"""Read approved requirements and reconcile them with execution records."""
from .engineering import affected, rule
from .registry import records, get, content
from .reviews import ROLES
from .model import require

KINDS = ROLES["requirements-reviewer"]-{"srs"}


def latest(project,kinds):
    return {k:rows[-1] for k,rows in records(project).items() if rows[-1]["type"] in kinds}


def check_document(project,row):
    if row["type"] not in KINDS:
        return
    meta=row.get("metadata",{})
    spec=meta["requirement"]
    rule(spec)
    require(meta.get("priority","P1") in ("P0","P1","P2","P3"),"Invalid priority")
    require(isinstance(meta.get("stakeholders",[]),list) and
            all(isinstance(s,str) and s.strip() for s in meta.get("stakeholders",[])), "Invalid stakeholders")
    require(row["owner"]==spec["owner"],"Requirement owner mismatch")
    active=project["requirements"].get(row["id"])
    if active:
        require(spec==active or spec["revision"]==active["revision"]+1,"Execution requirement mismatch")


def bound(project,req,spec):
    row=get(project,req)
    require(row["type"] in KINDS and row["status"]=="approved"
            and row["metadata"]["requirement"]==spec,"Approve a matching requirement document first")
    return {"id":req,"revision":row["revision"],"sha256":row["sha256"]}


def current(project,row):
    return row["status"]=="approved" and all(
        get(project,d["id"])["revision"]==d["revision"] and
        get(project,d["id"])["status"]=="approved" for d in row["dependencies"])


def command(root,project,args):
    rows=latest(project,KINDS)
    active=project["requirements"]
    def describe(row):
        return dict(id=row["id"],type=row["type"],title=row["title"],revision=row["revision"],
                    status=row["status"],priority=row["metadata"].get("priority","P1"),
                    parents=[d["id"] for d in row["dependencies"] if d["id"] in rows])
    match args:
        case ["list"]:
            return [describe(row) for row in rows.values()]
        case ["tree"]:
            return {k:describe(row)["parents"] for k,row in rows.items()}
        case ["impact",key]:
            require(key in rows or key in active,"Unknown requirement")
            ids={key}
            for _ in rows:
                ids.update(k for k,r in rows.items() if ids.intersection(describe(r)["parents"]))
            return dict(requirements=sorted(ids),tasks=sorted({t for i in ids for t in affected(project,i)}))
        case ["validate"] | ["coverage"]:
            gaps=[]
            for key,spec in active.items():
                if (key not in rows or not current(project,rows[key]) or
                        spec!=rows[key]["metadata"]["requirement"]):
                    gaps.append(key)
            from .registry import check_source
            for row in rows.values():
                check_source(root,row)
                check_document(project,row)
                content(root,row)
                if not current(project,row) and row["id"] not in gaps:
                    gaps.append(row["id"])
            require(args[0]=="coverage" or not gaps,"Missing or stale requirements: "+", ".join(gaps))
            return dict(documents=len(rows),execution=len(active),gaps=gaps,
                        tasks={k:affected(project,k) for k in active})
        case ["export-srs",file]:
            from pathlib import Path
            command(root,project,["validate"])
            target=Path(file).resolve()
            require(not target.is_relative_to(root),"Export outside the managed checkout")
            text=["# Software requirements · "+project["name"]]
            for key,row in sorted(rows.items()):
                spec=row["metadata"]["requirement"]
                text.extend([f"## {key} · {row['title']} (revision {row['revision']})",
                            "Source: "+spec["source"], "Scenario: "+spec["scenario"],
                            "Acceptance: "+spec["acceptance"],"Checks: "+", ".join(spec["checks"]),
                            "SHA-256: "+row["sha256"],content(root,row)])
            with target.open("x",encoding="utf8") as out:
                out.write("\n\n".join(text))
            return {"file":str(target),"count":len(rows)}
        case _:
            raise ValueError("Unknown requirements operation")
