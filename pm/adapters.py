"""Read-only portfolio and GitHub issue proposals. No network or publishing."""
from html import escape
from pathlib import Path
import json
import yaml
from .model import snapshot, require
from .render import save

def portfolio(paths, output):
    require(paths,"Provide project roots")
    projects=[]
    for path in paths:
        root=Path(path).resolve()/".project"
        s=snapshot(yaml.safe_load((root/"project.yaml").read_text()))
        projects.append(dict(name=s["name"],version=s["version"],done=s["done"],total=s["total"],
            blocked=sum(t["status"]=="Blocked" for t in s["tasks"].values()),
            open_decisions=sum(not d["resolution"] for d in s["decisions"].values()),
            next=s["batch"],dashboard=(root/"reports/index.html").as_uri()))
    html=['<!doctype html><meta charset=utf-8><title>InfraFrontier · Project portfolio</title><style>body{font:16px system-ui;margin:5%;color:#16374a}table{border-collapse:collapse}th,td{padding:14px;border-bottom:1px solid #b3c8d1;text-align:left}a{color:#106a6c}</style><h1>InfraFrontier · Project portfolio</h1><table><tr><th>Project</th><th>Snapshot</th><th>Accepted</th><th>Blocked</th><th>Decisions</th><th>Next batch</th></tr>']
    for x in projects:
        html.append(f"""<tr><td><a href="{escape(x['dashboard'])}">{escape(x['name'])}</a></td><td>{x['version']}</td><td>{x['done']}/{x['total']}</td><td>{x['blocked']}</td><td>{x['open_decisions']}</td><td>{escape(', '.join(x['next']))}</td></tr>""")
    save(output,"".join(html)+"</table>")
    return projects

def issues(path, milestone):
    return issue_rows(json.loads(Path(path).read_text()),milestone)


def issue_rows(rows,milestone):
    proposals={}
    for x in rows:
        if "pull_request" in x:
            continue
        if x.get("state","OPEN").upper()!="OPEN":
            continue
        number=int(x["number"])
        key=f"GH-{number}"
        require(key not in proposals,"Duplicate issue number")
        labels={l["name"].upper() for l in x.get("labels",[])}
        priorities=labels.intersection({"P0","P1","P2","P3"})
        require(len(priorities)<=1,f"Conflicting priorities on {key}")
        proposals[key]=dict(title=x["title"],owner=next((a["login"] for a in x.get("assignees",[])),"unassigned"),
            priority=next(iter(priorities),"P2"),milestone=milestone,checks=["test"],high=True)
    return proposals
