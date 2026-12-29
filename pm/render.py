from pathlib import Path
from html import escape
from datetime import datetime, timedelta
import json, os, tempfile

KINDS=("daily","weekly","milestone","management","engineering")

def save(path,text):
    with tempfile.NamedTemporaryFile("w",dir=path.parent,suffix=".tmp",delete=False,encoding="utf8") as f:
        f.write(text)
        f.flush()
        os.fsync(f.fileno())
    os.replace(f.name,path)

def rank(s,i):
    t=s["tasks"][i]
    return f"{i} {t['title']} · {t['effective']} (base {t['priority']}) · due {t['deadline']} · chain {t['chain'] or '?'}h · unlocks {t['unlocks']} · waiting since {t['waiting']}"

def report(s,kind):
    rows=s["tasks"]
    lines=[f"# InfraFrontier · {s['name']} — {kind}",f"Snapshot {s['version']} · {s['generated']} · {s['source']}",
           f"Accepted {s['done']}/{s['total']} committed · hours {s['effort'] or 'unknown'}",
           "## Milestones"]
    for k,m in s["milestones"].items():
        lines.append(f"- {k} {m['goal']} · {m['health']} · {m['done']}/{m['total']} · due {m['due']} · {m['criteria']}")
        if kind in ("weekly","milestone"):
            lines.append(f"  Remaining critical path {m['hours'] if m['hours'] is not None else 'unknown'}h · {' → '.join(m['path'])}")
    it=s["iteration"]
    lines+=["## Iteration",f"{it['id']} · {it['done']}/{len(it['tasks'])} accepted · {it['planned']}/{it['hours']}h planned · {', '.join(it['tasks'])}"]
    if it["planned"] is None or it["planned"]>it["hours"]:
        lines.append("Replan iteration estimates or budget.")
    lines+=["## Next allocation"]+["- "+rank(s,i) for i in s["batch"]]
    if not s["batch"]:
        lines.append("No ready work. Check pending reviews and blockers.")
    lines+=["## Blockers and decisions"]
    for i,t in rows.items():
        if t["status"]=="Blocked":
            lines.append(f"- {i} ({t['owner']}) · "+", ".join(t["reasons"]))
    for i,d in s["decisions"].items():
        if not d["resolution"]:
            lines.append(f"- {i} {d['owner']} · {d['due']} · {d['question']}")
    if kind in ("management","weekly","milestone"):
        lines+=["## Capacity and risks",f"Available {s['free']} of {s['capacity']}"]+[
            f"- {i} {v}" for i,v in s["risks"].items()]
        lines+=["Baseline "+", ".join(s["baseline"]),"Added "+", ".join(i for i,t in rows.items() if i not in s["baseline"] and s["milestones"][t["milestone"]]["committed"]),
                "Cancelled "+", ".join(i for i,t in rows.items() if t["status"]=="Cancelled")]
    if kind in ("daily","weekly"):
        since=datetime.fromisoformat(s["generated"])-timedelta(days=1 if kind=="daily" else 7)
        events=[e for e in s["events"] if datetime.fromisoformat(e["at"])>=since]
        lines+=["## Activity since "+since.isoformat(), "Accepted transitions "+str(sum(e.get("accepted",False) for e in events))]
        lines += [f"- {e['at']} {e['action']} {e['id']} {e['detail']}" for e in events]
    if kind!="management":
        lines+=["## Execution"]
        for i,t in rows.items():
            lines.append(f"- {i} {t['title']} · {t['status']} · {t['owner']}")
            if kind in ("engineering","milestone"):
                missing=sorted(set(t["checks"])-t["evidence"].keys())
                lines.append(f"  {t['revision']} · evidence {t['evidence']} · missing {missing} · reviewer {t['reviewer'] or 'pending'}")
    if "trace" in s:
        lines+=["## Requirements and evidence"]
        for k,r in s["trace"].items():
            lines.append(f"- {k}@{r['revision']} · {r['source']} → {r['adr']} → {r['contract']} → {r['tasks']} · pending {r['pending']}")
        lines+=["## Change requests"]
        for k,c in s["changes"].items():
            lines.append(f"- {k}@{c['revision']} · {c['state']} · {c['affected']} · {c['reason']}")
        lines+=["## Releases","Integrated revision "+(s["integration"] or {}).get("revision","pending")]
        lines.extend(f"- {k} · {r['status']} · {r['plan']['revision']}" for k,r in s["releases"].items())
    return "\n\n".join(lines)+"\n"

def render(root,s):
    out=root/"reports"
    out.mkdir(exist_ok=True)
    if "trace" in s:
        save(out/"trace.json",json.dumps(dict(source=s["source"],requirements=s["trace"],
            tasks={k:dict(revision=t["revision"],checks=t["evidence"],requirements=t["requirements"],
                         reviewer=t["reviewer"],status=t["status"]) for k,t in s["tasks"].items()}),indent=2,ensure_ascii=False))
    template=Path(__file__).with_name("board.html").read_text()
    template=template.replace("__CONTROLS__",Path(__file__).with_name("board.js").read_text())
    save(out/"index.html",template.replace("__SNAPSHOT__",json.dumps(s,ensure_ascii=False).replace("<",r"\u003c")))
    for k in KINDS:
        md=report(s,k)
        save(out/(k+".md"),md)
        save(out/(k+".html"),'<!doctype html><meta charset=utf-8><title>InfraFrontier · '+k+'</title><style>body{max-width:900px;margin:4vw auto;padding:16px}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:16px/1.6 system-ui;color:#183449}</style><a href="index.html">Dashboard</a><pre>'+escape(md)+'</pre>')
