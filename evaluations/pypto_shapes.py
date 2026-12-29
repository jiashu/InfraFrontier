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
    revision = subprocess.check_output(["git","-C",str(source),"rev-parse","HEAD"],text=True).strip()
    blob = subprocess.check_output(["git","-C",str(source),"show",revision+":"+SOURCE])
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
    git("config","user.name","Shape pilot")
    cli("init","Shape alignment")
    (repo/".project/owner.key").rename(folder/"owner")
    cli("bootstrap","compiler",actor="owner")
    (repo/"src").mkdir()
    (repo/"src/shape_utils.py").write_bytes(blob)
    git("add",".engineering",".agents","AGENTS.md","docs","src")
    git("commit","-qm","PyPTO shape utility "+revision)
    spec = dict(kind="numeric",expected=[1]*512)
    data = yaml.safe_load((ROOT/"examples/reference/baseline.yaml").read_text())
    data["milestones"]["M1"].update(goal="Shape alignment",criteria="All sampled shapes are aligned")
    data["tasks"]["T01"].update(paths=["src/shape_utils.py"],title="Repair alignment for small shapes")
    data["requirements"]["FR-01"].update(source=revision,contract="shape@1",
        scenario="Generate bounded aligned shapes",acceptance="512 deterministic shape probes pass",
        validators={"contract":spec})
    (folder/"baseline.yaml").write_text(yaml.safe_dump(data))
    cli("baseline",folder/"baseline.yaml",actor="owner")
    for role in ("ci","review"):
        cli("enroll",role,role,folder/role,actor="owner")
    def probe(path):
        return json.loads(subprocess.check_output([sys.executable,"-I","-B","-c",PROBE],cwd=path))["values"]
    before = probe(repo)
    report = dict(source=SOURCE,revision=revision,sha256=hashlib.sha256(blob).hexdigest(),
                  cases=len(before),failures_before=before.count(0),simulated_roles=True)
    if not report["failures_before"]:
        return dict(report,outcome="already passing")
    result = cli("run","T01","local-fix","--",sys.executable,"-I","-c",PATCH)
    candidate = result["revision"]
    path = cli("status")["tasks"]["T01"]["lease"]["path"]
    plan = dict(revision=candidate,requirements={"FR-01":1},checks={"contract":dict(
        environment="simulator",validator=spec,argv=[sys.executable,"-I","-B","-c",PROBE])})
    (folder/"plan.json").write_text(json.dumps(plan))
    cli("collect",path,folder/"plan.json",folder/"manifest.json")
    cli("attest","T01",folder/"manifest.json",actor="ci")
    cli("review","T01",candidate,actor="review")
    return dict(report,failures_after=probe(path).count(0),outcome="accepted deterministic repair")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout",type=Path)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(pilot(args.checkout,Path(tmp)),indent=2))
