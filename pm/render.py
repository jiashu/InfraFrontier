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


def export_readiness(root, view, destination):
    """Exclusive, script-free report containing only the public projection."""
    from .model import require
    target = Path(os.path.abspath(destination))
    require(not target.resolve().is_relative_to(root.resolve()) and not target.is_symlink(),
            "Choose a new file outside the project")
    require(not any(p.is_symlink() and not (str(p) in ("/var", "/tmp") and
                    p.resolve() == Path("/private") / p.name) for p in target.parents),
            "Use a regular directory")
    rows = []
    anchors = {}

    def link(ref):
        key = (ref["kind"], ref["id"], ref.get("revision"), ref.get("review_id"))
        anchor = anchors.setdefault(key, "ref-" + str(len(anchors) + 1))
        label = " · ".join(str(v) for v in key if v is not None)
        return f'<a href="#{anchor}">{escape(label)}</a>'

    for item in view["blockers"]:
        links = " ".join(map(link, item["refs"]))
        owner = item["role"] + " · " + (item.get("assignee", "restricted") or "unassigned")
        rows.append(f'<section><b>{escape(item["stage"])} · {escape(item["actual"])}</b>'
                    f'<p>{escape(item["action"])}</p>{escape(owner)}<p>{links}</p></section>')
    for item in view["impact"]:
        rows.append("<p>" + escape(item["status"]) + " · " +
                    " → ".join(map(link, item["path"])) + "</p>")
        if "previous" in item:
            rows.append("<p>Previous · " + link(item["previous"]) + "</p>")
    for item in view["approvals"] + view["comments"]:
        link(item["ref"])
    for item in view["defects"]:
        for ref in item["refs"]:
            link(ref)
    details = "".join(f'<li id="{anchor}">' +
                      escape(" · ".join(str(v) for v in key if v is not None)) + "</li>"
                      for key, anchor in anchors.items())
    stages = "".join(f'<li>{escape(s["id"])} · {escape(s["status"])}</li>' for s in view["stages"])
    snapshot = view["snapshot"]
    raw = escape(json.dumps(view, ensure_ascii=False, indent=2))
    document = f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Lifecycle readiness · InfraFrontier</title>
<style>body{{font:16px/1.5 system-ui;margin:4vw auto;padding:1rem;max-width:64rem;color:#17364a;overflow-wrap:anywhere}}
section,pre{{padding:1rem;background:#edf6f5;margin:1rem 0;border-left:4px solid #14776e}}
pre{{white-space:pre-wrap}}li:target{{background:#ffe7a9}}</style>
<body><header>InfraFrontier · Offline snapshot · {escape(snapshot["generated_at"])}</header>
<h1>Lifecycle readiness</h1><p>{escape(snapshot["project_id"])} · {escape(snapshot["head"])}</p>
<h2>Stages</h2><ol>{stages}</ol><h2>Actions and impact</h2>{''.join(rows) or 'No pending actions'}
<h2>References</h2><p>Documents and review bodies are not included. Consult the coordinator for current decisions.</p>
<ul>{details}</ul><details open><summary>Full assessment</summary><pre>{raw}</pre></details></body></html>"""
    fd = os.open(target, os.O_WRONLY | os.O_EXCL | os.O_CREAT | os.O_NOFOLLOW, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf8") as out:
            out.write(document)
    except BaseException:
        target.unlink(missing_ok=True)
        raise
