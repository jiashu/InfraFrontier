"""Human artifact review shared by the CLI and authenticated coordinator."""
from datetime import date
import hmac

from .engineering import key_digest, load
from .model import require, now
from .registry import get, content, check_source

ROLES = {
    "requirements-reviewer": {"business-requirement","system-requirement","requirement",
                              "functional-requirement","non-functional-requirement","srs"},
    "architecture-reviewer": {"architecture","adr"},
    "design-reviewer": {"hld","lld","interface"},
    "verification-reviewer": {"test-specification","test-case"},
    "integration-reviewer": {"integration","release"},
    "review": {"implementation"},
}


def actor(project,key):
    require(key, "Reviewer key required")
    value = key_digest(key)
    for name, row in project["actors"].items():
        if hmac.compare_digest(row["key"],value) and row["role"] in ROLES:
            return name
    raise ValueError("Unknown reviewer")


def record(review, who, action, **data):
    review["events"].append(dict(at=now(), actor=who, action=action, **data))


def supersede(project,row):
    if "review" in row:
        review = project["reviews"][row["review"]]
        record(review,"owner","superseded",previous=review["status"])
        review["status"]="superseded"
    row["status"]="superseded"


def submit(root,project,key,rev,names):
    row = get(project,key)
    require(str(row["revision"]) == rev and row["status"] == "draft", "Expected current draft")
    check_source(root,row)
    metadata = row.get("metadata",{})
    if ((row["type"]=="adr" and "decision" in metadata) or
            (row["type"]=="architecture" and "components" in metadata)):
        from .architecture import model, approved
        model(project,row)
        for dep in row["dependencies"]:
            current=get(project,dep["id"])
            require(current["revision"]==dep["revision"],"Stale design input")
            approved(root,project,current)
    if row["type"] in ("hld","lld","interface"):
        from .design import validate
        from .architecture import approved
        validate(project,row)
        for dep in row["dependencies"]:
            parent=get(project,dep["id"])
            require(parent["revision"]==dep["revision"],"Stale design parent")
            approved(root,project,parent)
    if row["type"] in ("test-specification","test-case"):
        from .verification import validate
        from .architecture import approved
        validate(project,row)
        for dep in row["dependencies"]:
            parent=get(project,dep["id"])
            require(parent["revision"]==dep["revision"],"Stale verification input")
            approved(root,project,parent)
    assigned = metadata.get("reviewers",names)
    require(isinstance(assigned,list) and assigned and len(assigned)==len(set(assigned))
            and (not names or names==assigned), "Provide distinct required reviewers")
    due = metadata.get("review_due")
    if due is not None:
        date.fromisoformat(due)
    author, _, email = row["author"].casefold().partition(" <")
    account = email.split("@")[0]
    for name in assigned:
        role = project["actors"][name]["role"]
        require(row["type"] in ROLES.get(role, set()), "Incompatible reviewer role")
        require(name.casefold() not in {author,account,row["owner"].casefold(),"owner",
                                       str(metadata.get("author","")).casefold()}, "Self review")
    reviews = project.setdefault("reviews",{})
    rid = "RV-"+str(len(reviews)+1)
    review = dict(id=rid,artifact=key,revision=int(rev),sha256=row["sha256"],status="submitted",
                  reviewers=assigned, due=due, events=[],comments={}, approvals=[])
    reviews[rid]=review
    row.update(status="submitted",review=rid)
    record(review,"owner","submit",reviewers=assigned)
    return review


def message(value):
    require(isinstance(value,str) and 0<len(value.strip())<=8000,"Provide 1–8000 characters")
    return value.strip()


def decide(root,project,who,rid,action,data):
    review=project["reviews"][rid]
    row=get(project,review["artifact"])
    require(who in review["reviewers"] and row["type"] in ROLES[project["actors"][who]["role"]],
            "Not assigned to this review")
    require(row.get("review")==rid and row["revision"]==review["revision"]
            and row["sha256"]==review["sha256"] and review["status"] in ("submitted","under-review","deferred"),
            "Closed or stale review")
    check_source(root,row)
    status="under-review"
    comments=review["comments"]
    if action=="comment":
        require(data.keys() <= {"text","blocking","start","end","reply_to"} and
                type(data.get("blocking",False)) is bool, "Invalid comment")
        if "start" in data or "end" in data:
            a,b=data["start"],data["end"]
            require(type(a) is type(b) is int and 1<=a<=b<=len(content(root,row).splitlines()),
                    "Line range outside snapshot")
        if "reply_to" in data:
            require(data["reply_to"] in comments,"No such thread")
        cid="C"+str(len(comments)+1)
        comments[cid]=dict(data,text=message(data["text"]),actor=who,resolved=False)
        if data.get("blocking"):
            review["approvals"]=[]
        record(review,who,action,comment=cid,body=data)
    elif action=="resolve":
        item=comments[data["comment"]]
        require(item["actor"]==who and not item["resolved"],"Only comment author can resolve")
        item["resolved"]=True
        record(review,who,action,comment=data["comment"])
    elif action=="approve":
        require(str(data["revision"])==str(row["revision"]) and who not in review["approvals"],
                "Stale or duplicate approval")
        require(all(c["resolved"] or not c.get("blocking") for c in comments.values()),
                "Blocking comments remain")
        require(all(n in project["actors"] for n in review["reviewers"]), "Reviewer retired, submit new revision")
        if row["type"] in ("hld","lld","interface","test-specification","test-case") or (row["type"]=="architecture" and "components" in row.get("metadata",{})):
            from .architecture import approved
            for dep in row["dependencies"]:
                current=get(project,dep["id"])
                require(current["revision"]==dep["revision"],"Architecture input changed")
                approved(root,project,current)
        review["approvals"].append(who)
        record(review,who,action,revision=row["revision"],sha256=row["sha256"])
        if set(review["approvals"])==set(review["reviewers"]):
            from .lineage import invalidate
            invalidate(project,row)
            status="approved"
    else:
        status={"request-changes":"changes-requested","reject":"rejected","defer":"deferred"}[action]
        record(review,who,action,reason=message(data["reason"]))
    row["status"]=review["status"]=status
    return review


def command(root,project,args,key):
    require(project.get("managed"),"Managed project required")
    reviews=project.get("reviews",{})
    match args:
        case ["show",rid]:
            return reviews[rid],False
        case ["history",artifact]:
            return [r for r in reviews.values() if r["artifact"]==artifact],False
        case ["pending"]:
            who=actor(project,key) if key else None
            return [r for r in reviews.values() if r["status"] in ("submitted","under-review","deferred")
                    and (not who or who in r["reviewers"])],False
    who=actor(project,key)
    match args:
        case ["approve",rid,rev]:
            data={"revision":rev}
        case ["comment",rid,file]:
            data=load(file)
        case ["resolve",rid,cid]:
            data={"comment":cid}
        case ["request-changes",rid,file]:
            data=load(file)
        case ["reject"|"defer",rid,reason]:
            data={"reason":reason}
        case _:
            raise ValueError("Invalid review operation")
    return decide(root,project,who,rid,args[0],data),True
