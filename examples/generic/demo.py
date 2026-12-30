"""A deterministic two-task project. All identities here are fixtures."""
import json
from pathlib import Path
import subprocess
import sys
import yaml

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"infrafrontier"


def demo(folder):
    folder=folder.resolve()
    folder.mkdir(mode=0o700)
    repo=folder/"project"
    repo.mkdir()
    def git(*args):
        return subprocess.check_output(["git","-C",repo,*args],text=True).strip()
    def cli(*args,actor=None):
        auth=["--owner-key" if actor=="owner" else "--actor-key",folder/actor] if actor else []
        return json.loads(subprocess.check_output([sys.executable,CLI,"--root",repo,"--json",*auth,*args]))
    git("init","-q")
    git("config","user.name","Fixture")
    git("config","user.email","example@example.invalid")
    cli("init","Record processing")
    (repo/".project/owner.key").rename(folder/"owner")
    cli("bootstrap","generic",actor="owner")
    git("add",".engineering","docs",".agents","AGENTS.md")
    git("commit","-qm","Reviewed inputs")
    plan=HERE/"baseline.yaml"
    cli("baseline",plan,actor="owner")
    for role in ("review","ci","release"):
        cli("enroll",role,role,folder/role,actor="owner")
    baseline=yaml.safe_load(plan.read_text())
    def collect(task,sha,tree,label):
        source=baseline["tasks"][task]
        req=source["requirements"][0]
        check=next(iter(baseline["requirements"][req]["checks"]))
        path=source["paths"][0]
        assertion={"Filter":"assert f([None,0,1])==[0,1]","Tally":"assert f([])==0 and f([1,2])==2"}[task]
        code=f"import runpy; f=runpy.run_path({path!r})['transform']; {assertion}"
        checks={check:dict(environment="simulator",argv=[sys.executable,"-I","-B","-c",code])}
        spec=folder/"checks.json"
        spec.write_text(json.dumps(dict(revision=sha,requirements={req:1},checks=checks)))
        output=folder/(label+task+".json")
        cli("collect",tree,spec,output)
        return output
    for task,body in (("Filter","[x for x in values if x is not None]"),("Tally","len(values)")):
        path=baseline["tasks"][task]["paths"][0]
        script=f"from pathlib import Path; p=Path({path!r}); p.parent.mkdir(exist_ok=True); p.write_text('def transform(values): return {body}\\n')"
        script+="; import subprocess; subprocess.run(['git','add',str(p)],check=True); subprocess.run(['git','commit','-qm','Transform'],check=True)"
        sha=cli("run",task,"worker","--",sys.executable,"-I","-c",script)["revision"]
        tree=cli("status")["tasks"][task]["lease"]["path"]
        cli("attest",task,collect(task,sha,tree,"candidate"),actor="ci")
        cli("review",task,sha,actor="review")
    git("merge","--ff-only",sha)
    integrated=folder/"integration.json"
    manifests={key:json.loads(collect(key,sha,tree,"merged").read_text()) for key in baseline["tasks"]}
    integrated.write_text(json.dumps(dict(revision=sha,tasks=manifests)))
    cli("integrate",integrated,actor="ci")
    return cli("assessment")


if __name__=="__main__":
    print(json.dumps(demo(Path(sys.argv[1])),indent=2))
