"""Trace the current cycle without rewriting historical approvals."""
import csv
from html import escape
import json
from pathlib import Path

from .actions import reset
from .model import require
from .registry import get, records


def graph(p):
    edges=[]
    def edge(a,b,relation):
        edges.append(dict(source=a,target=b,relation=relation))
    for key,rows in records(p).items():
        row=rows[-1]
        for ref in row["dependencies"]:
            link={"architecture":"satisfies","lld":"implements","test-case":"verified-by",
                  "test-specification":"verified-by","interface":"depends-on"}.get(row["type"],"derives-from")
            edge(ref["id"],key,link)
        if row["type"]=="test-case" and row.get("metadata",{}).get("task") in p["tasks"]:
            edge(key,"task:"+row["metadata"]["task"],"verified-by")
        if len(rows)>1:
            edge(key+"@"+str(len(rows)-1),key,"supersedes")
    for key,history in p.get("test_runs",{}).items():
        if history and history[-1].get("digest"):
            edge(key,"evidence:"+history[-1]["digest"],"verified-by")
    integration=p.get("integration")
    for key,t in p["tasks"].items():
        task="task:"+key
        for req in t["requirements"]:
            edge(req,task,"implements")
        for dep in t["deps"]:
            edge("task:"+dep,task,"depends-on")
        if t.get("design"):
            edge(t["design"]["id"],task,"implements")
        if t.get("revision"):
            commit="commit:"+t["revision"]
            edge(task,commit,"implements")
            for check,sha in t["evidence"].items():
                edge(commit,"evidence:"+sha,"verified-by")
                if integration:
                    edge("evidence:"+sha,"integration:"+integration["revision"],"integrated-in")
            if integration:
                edge(commit,"integration:"+integration["revision"],"integrated-in")
    for tag,r in p["releases"].items():
        edge("integration:"+r["integration"]["revision"],"release:"+tag,"released-in")
    return edges


def walk(edges,start,back=False):
    a,b=("target","source") if back else ("source","target")
    seen={start}
    queue=[start]
    while queue:
        item=queue.pop()
        for e in edges:
            if e[a]==item and e[b] not in seen:
                seen.add(e[b])
                queue.append(e[b])
    return sorted(seen-{start})


def impact(p,key):
    items=records(p)
    require(key in items or key in p["requirements"],"Unknown artifact")
    downstream=walk(graph(p),key)
    return dict(artifacts=[k for k in downstream if k in items],
                tasks=[k[5:] for k in downstream if k.startswith("task:")],downstream=downstream)


def hold(p,key):
    affected=impact(p,key)
    require(not any(p["tasks"][k]["state"]=="Running" for k in affected["tasks"]),
            "Recover affected workers first")
    p.setdefault("artifact_holds",{})[key]=affected["tasks"]


def invalidate(p,row):
    key=row["id"]
    holds=p.get("artifact_holds",{})
    if key not in holds:
        return
    affected=impact(p,key)
    require(not any(p["tasks"][k]["state"]=="Running" for k in affected["tasks"]),"Affected workers running")
    for downstream in affected["artifacts"]:
        item=get(p,downstream)
        if item["status"] in ("approved","submitted","deferred","under-review"):
            from .reviews import record
            review=p["reviews"][item["review"]]
            record(review,"coordinator","invalidated",source=key,revision=row["revision"])
            review["status"]=item["status"]="invalidated"
    if row["type"] in ("test-specification","test-case"):
        p.pop("integration",None)
    if affected["tasks"]:
        reset(p,affected["tasks"],"Revised "+key)
        p.pop("integration",None)
        for t in affected["tasks"]:
            p["tasks"][t]["attempt"]=0
    del holds[key]


def gaps(p):
    errors=[]
    edges=graph(p)
    for key,history in records(p).items():
        row=history[-1]
        if not any(key in (e["source"],e["target"]) and e["relation"]!="supersedes" for e in edges):
            errors.append([key,"orphan"])
        if row["status"]!="approved":
            errors.append([key,row["status"]])
        for d in row["dependencies"]:
            if get(p,d["id"])["revision"]!=d["revision"]:
                errors.append([key,"stale "+d["id"]])
    return errors


def command(root,p,cmd,args):
    edges=graph(p)
    if cmd=="impact":
        if len(args)==4 and args[0]=="compare":
            _,key,a,b=args
            left,right=(get(p,key,r) for r in (a,b))
            return dict(changed=[k for k in ("sha256","dependencies","metadata","title","owner")
                                 if left.get(k)!=right.get(k)],current_impact=impact(p,key))
        key,rev=args
        require(str(get(p,key)["revision"])==rev,"Preview current revision only")
        return impact(p,key)
    match args:
        case ["forward"|"backward",key]:
            if key not in records(p) and key in p["tasks"]:
                key="task:"+key
            require(key in records(p) or any(key in (e["source"],e["target"]) for e in edges),"Unknown node")
            return walk(edges,key,args[0]=="backward")
        case ["gaps"]:
            return gaps(p)
        case ["matrix"]:
            return {key:walk(edges,key) for key in p["requirements"]}
        case ["export",name]:
            path=Path(name).resolve()
            require(not path.is_relative_to(root),"Export to a new external file")
            require(path.suffix in (".json",".csv",".html"),"Use JSON, CSV or HTML")
            with path.open("x",encoding="utf8",newline="") as out:
                if path.suffix==".json":
                    json.dump(edges,out,indent=2)
                elif path.suffix==".csv":
                    writer=csv.DictWriter(out,fieldnames=["source","relation","target"])
                    writer.writeheader()
                    writer.writerows(edges)
                else:
                    out.write('<!doctype html><meta charset="utf-8"><title>Trace</title><h1>Trace</h1>')
                    for e in edges:
                        out.write("<p>"+escape(e["source"]+" → "+e["target"]+" · "+e["relation"])+"</p>")
            return dict(edges=len(edges),file=str(path))
        case _:
            raise ValueError("Unknown trace operation")
