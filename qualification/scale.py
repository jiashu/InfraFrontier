"""Synthetic storage, graph, dashboard and authenticated read measurements."""
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import resource
import secrets
import sys
import tempfile
from time import perf_counter
from pm.actions import project,task
from pm.console import Coordinator
from pm.lineage import graph
from pm.model import snapshot
from pm.render import render


def fixture(root):
    p=project("Scale")
    rows={}
    p.update(project_id=secrets.token_hex(16),managed=True,base="0"*40,actors={},
             releases={},requirements={},registry=dict(schema=1,items=rows))
    p["milestones"]["M"]=dict(goal="Scale",criteria="Reviewed",due="2030-01-01",committed=True)
    for i in range(500):
        key="R"+str(i)
        p["requirements"][key]=dict(revision=1)
        p["tasks"]["T"+str(i)]=task(key,"M","team",requirements=[key],hours=1)
        rows[key]=[dict(id=key,type="requirement",revision=1,dependencies=[])]
        design="D"+str(i)
        rows[design]=[dict(id=design,type="lld",revision=1,
                           dependencies=[dict(id="R"+str((i+j)%500),revision=1) for j in range(9)])]
    for i in range(5):
        p["actors"][str(i)]=dict(role="review",key=sha256(str(i).encode()).hexdigest())
    folder=root/".project"
    folder.mkdir(parents=True,mode=0o700)
    state=folder/"project.yaml"
    state.write_text(json.dumps(p))
    return p,state.stat().st_size


def measure(browser=None):
    with tempfile.TemporaryDirectory() as tmp:
        roots=[Path(tmp).resolve()/str(i) for i in range(3)]
        data=[fixture(root) for root in roots]
        start=perf_counter()
        edges=[len(graph(p)) for p,_ in data]
        assert edges==[5000]*3
        trace=perf_counter()-start
        start=perf_counter()
        for root,(p,_) in zip(roots,data):
            render(root/".project",snapshot(p))
        dashboard=perf_counter()-start
        browser_seconds=None
        if browser:
            from playwright.sync_api import sync_playwright
            import shutil
            with sync_playwright() as automation:
                chrome=automation.chromium.launch(executable_path=shutil.which(browser))
                page=chrome.new_page()
                errors=[]
                page.on("pageerror",lambda exc: errors.append(str(exc)))
                start=perf_counter()
                page.goto((roots[0]/".project/reports/index.html").as_uri())
                page.wait_for_function("document.body.innerText.includes('Iteration') && Object.keys(p.tasks).length===500")
                browser_seconds=perf_counter()-start
                chrome.close()
                assert not errors,errors
        services=list(map(Coordinator,roots))
        def read(i):
            service=services[i%3]
            session=service.request("session",dict(key=str(i)),"","")
            start=perf_counter()
            result=service.request("project",None,session["cookie"],session["csrf"])
            assert result["project_id"]==data[i%3][0]["project_id"] and len(result["tasks"])==500
            return perf_counter()-start
        with ThreadPoolExecutor(max_workers=5) as pool:
            times=list(pool.map(read,range(5)))
        return dict(browser_seconds=browser_seconds,projects=3,artifacts_each=1000,tasks_each=500,requirements_each=500,
                    links_each=5000,sessions=5,state_bytes_each=data[0][1],
                    dashboard_bytes_each=(roots[0]/".project/reports/index.html").stat().st_size,
                    graph_total_seconds=trace,dashboard_render_total_seconds=dashboard,
                    overview_seconds=times,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*
                    (1 if sys.platform=="darwin" else 1024))


if __name__=="__main__":
    print(json.dumps(measure(*sys.argv[1:]),indent=2))
