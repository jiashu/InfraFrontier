"""Run a local engineering example in a new directory. All roles are simulated."""
from pathlib import Path
import json
import os
import subprocess
import sys

HERE=Path(__file__).resolve().parent
CLI=HERE.parents[1]/"infrafrontier"


def demo(tmp):
    tmp.mkdir(mode=0o700,parents=True,exist_ok=False)
    repo=tmp/"project"
    repo.mkdir()
    def git(*args):
        subprocess.run(["git","-C",str(repo),*args],check=True)
    def cli(*args,actor=None):
        cmd=[sys.executable,str(CLI),"--root",str(repo),"--json"]
        if actor:
            cmd+=["--owner-key" if actor=="owner" else "--actor-key",str(tmp/actor)]
        result=json.loads(subprocess.check_output(cmd+list(map(str,args))))
        print(f"{args[0]:12}",result.get("done",""),result.get("queue",""))
        return result
    git("init","-q")
    git("config","user.name","InfraFrontier Example")
    git("config","user.email","demo@example.invalid")
    cli("init","Reference copy · simulated roles")
    (repo/".project/owner.key").rename(tmp/"owner")
    cli("bootstrap","runtime",actor="owner")
    git("add",".engineering","docs","AGENTS.md",".agents")
    git("commit","-qm","Record trusted inputs")
    cli("baseline",HERE/"baseline.yaml",actor="owner")
    for kind in ("ci","review","release"):
        cli("enroll",kind,kind,tmp/kind,actor="owner")
    cli("change","propose","CR-1",HERE/"change.yaml")
    cli("change","approve","CR-1","1",actor="owner")
    worker="""from pathlib import Path
import subprocess
Path("src").mkdir()
Path("src/copy.py").write_text("def copy(x):\\n    return bytes(x)\\n")
subprocess.run(["git","add","src/copy.py"],check=True)
subprocess.run(["git","commit","-qm","Independent copy"],check=True)"""
    sha=cli("run","T01","worker","--",sys.executable,"-c",worker)["revision"]
    worktree=cli("status")["tasks"]["T01"]["lease"]["path"]
    def collect(label):
        plan=tmp/(label+".plan")
        manifest=tmp/(label+".json")
        checks={}
        for name,src in (("contract","x=bytearray(b'abc'); y=f(x); x.clear(); assert y==b'abc'"),
                         ("empty","assert f(bytearray())==b''")):
            code='import runpy; f=runpy.run_path("src/copy.py")["copy"]; '+src
            checks[name]=dict(environment="simulator",argv=[sys.executable,"-c",code])
        plan.write_text(json.dumps(dict(revision=sha,requirements={"FR-01":2},checks=checks)))
        cli("collect",worktree,plan,manifest)
        return manifest
    cli("attest","T01",collect("candidate"),actor="ci")
    cli("review","T01",sha,actor="review")
    git("merge","--ff-only","--quiet",sha)
    bundle=tmp/"integrated.json"
    bundle.write_text(json.dumps(dict(revision=sha,tasks={"T01":json.loads(collect("recheck").read_text())})))
    cli("integrate",bundle,actor="ci")
    plan=tmp/"rollout.json"
    plan.write_text(json.dumps(dict(revision=sha,scenario="pass",rollback="restore prior revision",monitor="copy failures",stop="any mismatch")))
    cli("release","example",plan,actor="release")
    cli("close","example","Simulation complete. No deployment.",actor="release")
    observed=cli("performance")["overall"]
    if observed["outcomes"]!={"accepted":1} or observed["submitted"]!=1:
        raise ValueError("Reference performance record differs from the release")
    cli("dashboard")
    print(repo/".project/reports/index.html")


if __name__=="__main__":
    if len(sys.argv)!=2:
        sys.exit("Provide a new example directory")
    demo(Path(sys.argv[1]).resolve())
