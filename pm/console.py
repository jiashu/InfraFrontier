"""Local artifact review. One project, one loopback process, no persisted sessions."""
import fcntl
import hmac
import secrets
import time
from pathlib import Path

import yaml

from .engineering import digest, load
from .model import now, require
from .registry import content, get, records
from .render import save
from .reviews import ROLES, decide


class Coordinator:
    def __init__(self,root):
        self.root=root.resolve()
        self.directory=self.root/".project"
        self.state=self.directory/"project.yaml"
        self.sessions={}

    def authorize(self, project, token, nonce):
        session = self.sessions.get(token)
        if not session or session[0] <= time.monotonic():
            raise PermissionError()
        _, name, value, expected, identity = session
        actor = project["actors"].get(name, {})
        if (not nonce.isascii() or identity != project.get("project_id") or actor.get("role") not in ROLES
                or actor.get("key") != value or not hmac.compare_digest(nonce, expected)):
            raise PermissionError()
        return name

    def request(self,route,body,token,nonce):
        if route == "lifecycle/readiness":
            from .readiness import evaluate
            require(body is None, "Read-only endpoint")
            if not token or token not in self.sessions or not nonce.isascii():
                raise PermissionError()
            return evaluate(self.root, lambda p: self.authorize(p, token, nonce))
        folder=self.directory
        require(folder.is_dir() and folder.resolve()==folder and not self.state.is_symlink()
                and not (folder/".lock").is_symlink(),"Invalid project")
        with (folder/".lock").open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            project=load(self.state)
            require(project.get("managed"),"Managed project required")
            moment=time.monotonic()
            self.sessions={k:v for k,v in self.sessions.items() if v[0]>moment}
            if route=="session" and body is not None:
                value=digest(body["key"].strip().encode())
                for name,actor in project["actors"].items():
                    if actor["role"] in ROLES and hmac.compare_digest(actor["key"],value):
                        token=secrets.token_urlsafe(32)
                        nonce=secrets.token_urlsafe(32)
                        self.sessions[token]=(moment+900,name,value,nonce,project.get("project_id"))
                        return {"user":name,"csrf":nonce,"cookie":token}
                raise PermissionError()
            name=self.authorize(project,token,nonce)
            if body is None:
                return self.read(project,route,name)
            if route=="logout":
                del self.sessions[token]
                return {"ok":True}
            area,rid,kind=route.split("/")
            require(area=="reviews" and kind in ("comments","decisions"),"Unknown endpoint")
            review=project["reviews"][rid]
            require(type(body.get("data")) is dict,"Invalid data")
            require(body["version"]==len(review["events"]) and body["sha256"]==review["sha256"],
                    "Refresh the review")
            action=body["action"]
            allowed=("comment","resolve") if kind=="comments" else ("approve","request-changes","reject","defer")
            require(action in allowed,"Invalid action")
            result=decide(self.root,project,name,rid,action,body["data"])
            project["events"].append(dict(at=now(),action="reviews",id=rid,detail=result["events"][-1]))
            save(self.state,yaml.safe_dump(project,sort_keys=False,allow_unicode=True))
            return result

    def read(self,p,route,name):
        visible_types = ROLES[p["actors"][name]["role"]]

        def artifact(row):
            if row["type"] in visible_types:
                return row
            metadata = {k: v for k, v in row.get("metadata", {}).items() if k != "reviewers"}
            return dict(row, metadata=metadata)

        def review_view(review):
            row = get(p, review["artifact"], review["revision"])
            if row["type"] in visible_types:
                return review
            # Event payloads, comments and approvals may repeat reviewer identities.
            public = {k: review[k] for k in ("id", "artifact", "revision", "sha256", "status")}
            return dict(public, restricted=True)

        match route.split("/"):
            case ["project"]:
                from .onboard import status
                return dict(project_id=p.get("project_id"),onboarding=status(self.root),name=p["name"],user=name,base=p["base"],tasks={k:dict(
                    state=t["state"],deps=t["deps"],worker=t.get("worker"),checks=t["checks"],
                    evidence=t.get("evidence",{})) for k,t in p["tasks"].items()},
                    integration=(p.get("integration") or {}).get("revision"),
                    releases={k:r["status"] for k,r in p["releases"].items()})
            case ["lifecycle"]:
                from .lifecycle import command
                return command(self.root,p,["status"],False)[0] if "lifecycle" in p else None
            case ["verification"]:
                from .verification import command
                return command(self.root,p,["report"])
            case ["trace"]:
                from .lineage import graph,gaps
                return dict(edges=graph(p),gaps=gaps(p),holds=p.get("artifact_holds",{}))
            case ["design"]:
                from .design import command
                return command(self.root,p,["coverage"])
            case ["architecture"]:
                from .architecture import report
                return report(self.root,p)
            case ["requirements"]:
                from .specifications import command
                return {kind:command(self.root,p,[kind]) for kind in ("list","tree","coverage")}
            case ["artifacts"]:
                return [artifact(rows[-1]) for rows in records(p).values()]
            case ["artifacts",key]:
                return [artifact(row) for row in records(p)[key]]
            case ["artifacts",key,"revisions",rev]:
                from .registry import command
                row=get(p,key,rev)
                diff=command(self.root,p,["diff",key,str(int(rev)-1),rev],False)[0] if int(rev)>1 else ""
                return dict(row=artifact(row),document=content(self.root,row),diff=diff)
            case ["reviews"]:
                return [review_view(r) for r in p.get("reviews",{}).values()]
            case ["reviews",rid]:
                return review_view(p["reviews"][rid])
            case ["audit"]:
                return [{"review":r["id"],**e} for r in p.get("reviews",{}).values() for e in review_view(r).get("events", [])]
            case _:
                raise KeyError(route)


def application(root,port):
    from fastapi import FastAPI, Request
    from fastapi.responses import FileResponse, JSONResponse
    app=FastAPI(openapi_url=None,docs_url=None,redoc_url=None)
    coordinator=Coordinator(root)
    host=f"127.0.0.1:{port}"
    assets=Path(__file__).parent

    @app.middleware("http")
    async def protect(request: Request,call_next):
        if request.headers.get("host")!=host:
            return JSONResponse({"error":"Invalid host"},403)
        response=await call_next(request)
        response.headers.update({"Cache-Control":"no-store","X-Content-Type-Options":"nosniff",
            "Content-Security-Policy":"default-src 'self'; frame-ancestors 'none'; object-src 'none'; base-uri 'none'"})
        return response

    @app.get("/")
    def index():
        return FileResponse(assets/"console.html")

    @app.get("/console.js")
    def script():
        return FileResponse(assets/"console.js")

    @app.get("/console.css")
    def styles():
        return FileResponse(assets/"console.css")

    @app.api_route("/api/v1/{route:path}",methods=["GET","POST"])
    async def api(route:str,request: Request):
        try:
            body=None
            if request.method=="POST":
                if (request.headers.get("origin")!="http://"+host or
                        request.headers.get("content-type")!="application/json"):
                    raise PermissionError()
                raw=await request.body()
                require(len(raw)<=65536,"Large request")
                body=await request.json()
                require(isinstance(body,dict),"Expected JSON object")
            args=(route,body,request.cookies.get("if_review"),request.headers.get("x-review-token",""))
            if route == "lifecycle/readiness":
                from starlette.concurrency import run_in_threadpool
                data = await run_in_threadpool(coordinator.request, *args)
            else:
                data=coordinator.request(*args)
            if route=="session" and body is not None:
                cookie=data.pop("cookie")
                response=JSONResponse(data)
                response.set_cookie("if_review",cookie,httponly=True,samesite="strict",max_age=900,path="/api/v1")
                return response
            return data
        except PermissionError:
            return JSONResponse({"error":"Sign in with an active reviewer key"},403)
        except (ValueError,KeyError,IndexError,TypeError,AttributeError,OSError,yaml.YAMLError):
            return JSONResponse({"error":"Invalid or stale request. Refresh and check permissions."},409)
    return app


def serve(root,port):
    try:
        import uvicorn
        app=application(root,port)
    except ImportError:
        raise ValueError("Install requirements-console.txt") from None
    require(1<=port<=65535,"Invalid port")
    uvicorn.run(app,host="127.0.0.1",port=port,access_log=False,proxy_headers=False)
