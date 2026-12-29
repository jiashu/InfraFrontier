"""Run a local PyPTO shape regression in a disposable managed project."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import yaml

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "tests/st/fuzz/src/core/shape_utils.py"
PROBE = """
import json, random, runpy
f = runpy.run_path("src/shape_utils.py")["generate_aligned_shape"]
values = []
for dtype,width in (("FP32",4),("FP16",2),("INT8",1),("INT32",4)):
    for limit in range(1,129):
        rows,cols = f(random.Random(limit),dtype,limit)
        valid = 1<=rows<=limit and 1<=cols<=limit and (cols==1 or cols*width%32==0)
        values.append(int(valid))
print(json.dumps(dict(values=values)))
"""
PATCH = """
from pathlib import Path
import subprocess
p=Path("src/shape_utils.py")
s=p.read_text()
old="return (clamped, clamped)"
if s.count(old)!=1:
    raise ValueError("Different upstream implementation")
p.write_text(s.replace(old,"return (clamped, 1)"))
subprocess.run(["git","commit","-qm","Keep fallback columns aligned","--",str(p)],check=True)
"""


def pilot(source, folder):
    return run_case(source,folder,source_path=SOURCE,input_file="src/shape_utils.py",
                    edit="src/shape_utils.py",profile="compiler",title="Repair alignment for small shapes",
                    contract="shape@1",acceptance="512 deterministic shape probes pass",
                    cases=512,probe_code=PROBE,patch=PATCH)


def run_case(source,folder,*,source_path,input_file,edit,profile,title,contract,acceptance,cases,probe_code,patch):
    revision = subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()
    blob = subprocess.check_output(["git","-C",str(source),"show",revision+":"+source_path])
    repo = folder/"project"
    repo.mkdir()

    def git(*args):
        return subprocess.check_output(["git","-C",str(repo),*args],text=True).strip()

    def cli(*args, actor=None):
        cmd = [sys.executable,str(ROOT/"infrafrontier"),"--root",str(repo),"--json"]
        if actor:
            cmd += ["--owner-key" if actor=="owner" else "--actor-key",str(folder/actor)]
        return json.loads(subprocess.check_output(cmd+list(map(str,args))))

    git("init","-q")
    git("config","user.email","pilot@example.invalid")
    git("config","user.name","InfraFrontier rehearsal")
    cli("init",title)
    (repo/".project/owner.key").rename(folder/"owner")
    cli("bootstrap",profile,actor="owner")
    (repo/"src").mkdir()
    (repo/input_file).write_bytes(blob)
    git("add",".engineering",".agents","AGENTS.md","docs","src")
    git("commit","-qm","Import reviewed module "+revision)
    spec = dict(kind="numeric",expected=[1]*cases)
    data = yaml.safe_load((ROOT/"examples/reference/baseline.yaml").read_text())
    data["milestones"]["M1"].update(goal=title,criteria=acceptance)
    data["tasks"]["T01"].update(paths=[edit],title=title)
    data["requirements"]["FR-01"].update(source=revision,contract=contract,
        scenario=title,acceptance=acceptance,
        validators={"contract":spec})
    (folder/"baseline.yaml").write_text(yaml.safe_dump(data))
    cli("baseline",folder/"baseline.yaml",actor="owner")
    for role in ("ci","review","release"):
        cli("enroll",role,role,folder/role,actor="owner")
    def probe(path):
        return json.loads(subprocess.check_output([sys.executable,"-I","-B","-c",probe_code],cwd=path))["values"]
    before = probe(repo)
    report = dict(source=source_path,revision=revision,sha256=hashlib.sha256(blob).hexdigest(),
                  cases=len(before),failures_before=before.count(0),simulated_roles=True)
    if not report["failures_before"]:
        return dict(report,outcome="already passing")
    result = cli("run","T01","local-fix","--",sys.executable,"-I","-c",patch)
    candidate = result["revision"]
    path = cli("status")["tasks"]["T01"]["lease"]["path"]
    plan = dict(revision=candidate,requirements={"FR-01":1},checks={"contract":dict(
        environment="simulator",validator=spec,argv=[sys.executable,"-I","-B","-c",probe_code])})
    (folder/"plan.json").write_text(json.dumps(plan))
    cli("collect",path,folder/"plan.json",folder/"manifest.json")
    cli("attest","T01",folder/"manifest.json",actor="ci")
    cli("review","T01",candidate,actor="review")
    git("merge","--ff-only","--quiet",candidate)
    integrated = folder/"independent"
    git("worktree","add","-q","--detach",str(integrated),candidate)
    rollout = folder/"rollout.json"
    rollout.write_text(json.dumps(dict(revision=candidate,scenario="pass",
        rollback="Restore previous revision",monitor="Contract failures",stop="First mismatch")))
    for name in ("drill","retry"):
        output = folder/(name+".json")
        cli("collect",integrated,folder/"plan.json",output)
        bundle = folder/"bundle.json"
        bundle.write_text(json.dumps(dict(revision=candidate,tasks={"T01":json.loads(output.read_text())})))
        cli("integrate",bundle,actor="ci")
        cli("release-check")
        cli("release",name,rollout,actor="release")
        if name=="drill":
            cli("rollback",name,"Simulated stop, no deployment",actor="release")
            if cli("health")["release_check"]["ready"]:
                raise ValueError("Rollback failed to invalidate readiness")
        else:
            cli("close",name,"Simulated closure, no deployment",actor="release")
    health = cli("health")
    state = cli("status")
    return dict(report,failures_after=probe(integrated).count(0),
                outcome="accepted deterministic change",deployment=False,
                rollback_invalidated=True,closed=state["releases"]["retry"]["status"]=="closed",
                archived_objects=health["archived_objects"],local_checks=health["healthy"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout",type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(pilot(args.checkout,Path(tmp)),indent=2))
