import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

BASE=Path(__file__).resolve().parents[1]
EX=BASE/"examples/reference"


class Managed(unittest.TestCase):
    def cli(self,*args,actor=None,fail=False):
        cmd=[sys.executable,str(BASE/"infrafrontier"),"--root",str(self.repo),"--json"]
        if actor:
            cmd.extend(["--owner-key" if actor=="owner" else "--actor-key",str(self.tmp/actor)])
        p=subprocess.run(cmd+list(map(str,args)),text=True,capture_output=True)
        self.assertEqual(p.returncode!=0,fail,p.stderr or str(args))
        return p.stderr if fail else json.loads(p.stdout)

    def git(self,*args,root=None):
        return subprocess.check_output(["git","-C",str(root or self.repo),*args],text=True,stderr=subprocess.STDOUT).strip()

    def setUp(self):
        d=tempfile.TemporaryDirectory()
        self.addCleanup(d.cleanup)
        self.tmp=Path(d.name)
        self.repo=self.tmp/"repo"
        self.repo.mkdir()
        self.git("init","-q")
        self.git("config","user.email","infrafrontier@example.invalid")
        self.git("config","user.name","Test")
        self.cli("init","Test")
        (self.repo/".project/owner.key").rename(self.tmp/"owner")
        self.cli("bootstrap","runtime",actor="owner")
        self.git("add","AGENTS.md",".engineering",".agents","docs")
        self.git("commit","-qm","Bootstrap")
        self.cli("baseline",EX/"baseline.yaml",actor="owner")
        for name in ("review","ci","release"):
            self.cli("enroll",name,name,self.tmp/name,actor="owner")

    def start(self):
        lease=self.cli("dispatch","T01","worker")["result"]
        return Path(lease["path"]),lease["id"]

    def test_change(self):
        self.cli("change","propose","CR1",EX/"change.yaml")
        self.cli("dispatch","T01","worker",fail=True)
        self.cli("change","amend","CR1",EX/"change.yaml")
        self.cli("change","approve","CR1","1",actor="owner",fail=True)
        result=self.cli("change","approve","CR1","2",actor="owner")
        self.assertEqual(result["trace"]["FR-01"]["revision"],2)
        self.assertEqual(result["tasks"]["T01"]["checks"],["contract","empty"])

    def test_recovery(self):
        path,token=self.start()
        self.cli("checkpoint","T01",token,"reproducer saved")
        self.cli("recover","T01","stopped, inspected",actor="owner")
        self.cli("task","resume","T01",actor="owner")
        other,next_token=self.start()
        self.assertNotEqual(path,other)
        self.cli("finish","T01",token,fail=True)
        self.cli("task","submit","T01","fake",fail=True)
        (other/"bad.txt").write_text("bad")
        self.git("add","bad.txt",root=other)
        self.git("commit","-qm","Outside scope",root=other)
        self.assertIn("scope",self.cli("finish","T01",next_token,fail=True))

    def test_release(self):
        path,token=self.start()
        (path/"src").mkdir()
        (path/"src/copy.py").write_text("def copy(x): return bytes(x)\n")
        self.git("add","src",root=path)
        self.git("commit","-qm","Reference",root=path)
        sha=self.cli("finish","T01",token)["result"]["revision"]
        log=self.tmp/"log"
        log.write_bytes(subprocess.check_output([sys.executable,"-c",
            'import runpy; f=runpy.run_path("src/copy.py")["copy"]; a=bytearray(b"abc"); b=f(a); a.clear(); assert b==b"abc"; print("pass")'],cwd=path))
        manifest=self.tmp/"run.json"
        check=dict(run="test-1",result="pass",environment="simulator",artifact=str(log),
                   sha256=hashlib.sha256(log.read_bytes()).hexdigest())
        data=dict(revision=sha,requirements={"FR-01":1},checks={"contract":check})
        manifest.write_text(json.dumps(data))
        self.cli("attest","T01",manifest,actor="review",fail=True)
        log.write_bytes(b"bad")
        self.cli("attest","T01",manifest,actor="ci",fail=True)
        log.write_bytes(b"pass\n")
        self.cli("attest","T01",manifest,actor="ci")
        self.cli("review","T01",sha,actor="review")
        self.git("merge","--ff-only",sha)
        manifest.write_text(json.dumps(dict(revision=sha,tasks={"T01":data})))
        self.cli("integrate",manifest,actor="ci")
        manifest.write_text(json.dumps(dict(revision=sha,scenario="pass",rollback="restore",monitor="bytes",stop="mismatch")))
        self.cli("release","v1",manifest,actor="owner",fail=True)
        self.cli("release","v1",manifest,actor="release")
        self.cli("rollback","v1","operator restored baseline",actor="release")
        self.cli("cycle","v1",EX/"baseline.yaml",actor="owner",fail=True)
        self.cli("release","v2",manifest,actor="release",fail=True)
        bundle=self.tmp/"rechecked.json"
        bundle.write_text(json.dumps(dict(revision=sha,tasks={"T01":data})))
        self.cli("integrate",bundle,actor="ci")
        deployment = dict(environment="staging",artifact="sha256:"+"a"*64)
        manifest.write_text(json.dumps(dict(json.loads(manifest.read_text()),deployment=deployment)))
        self.cli("release","v2",manifest,actor="release")
        self.cli("deployment-export","v2",actor="review",fail=True)
        request = self.cli("deployment-export","v2",actor="release")
        self.assertEqual(request["request"]["deployment"],deployment)
        self.cli("close","v2","observed",actor="release",fail=True)
        data = dict(status="closed",observation="observed",run_id="test",request_id="wrong")
        manifest.write_text(json.dumps(data))
        self.cli("deployment-result","v2",manifest,actor="release",fail=True)
        data["request_id"]=request["request_id"]
        manifest.write_text(json.dumps(data))
        self.cli("deployment-result","v2",manifest,actor="release")
        self.cli("deployment-result","v2",manifest,actor="release",fail=True)
        result=self.cli("cycle","v2",EX/"baseline.yaml",actor="owner")
        self.assertEqual(result["releases"]["v2"]["status"],"closed")
        self.assertEqual(result["queue"],["T01"])
        self.assertIsNone(result["integration"])

    def test_worker_and_collection(self):
        code="""from pathlib import Path
import subprocess
Path("src").mkdir()
Path("src/copy.py").write_text("def copy(x): return bytes(x)")
subprocess.run(["git","add","src"],check=True)
subprocess.run(["git","commit","-qm","Task"],check=True)
"""
        result=self.cli("run","T01","worker","--",sys.executable,"-c",code)
        path=Path(self.cli("status")["tasks"]["T01"]["lease"]["path"])
        plan=self.tmp/"plan.json"
        plan.write_text(json.dumps(dict(revision=result["revision"],requirements={"FR-01":1},
            checks={"contract":dict(environment="simulator",argv=[sys.executable,"-c","import runpy; assert runpy.run_path('src/copy.py')['copy'](b'a') == b'a'"])})))
        manifest=self.tmp/"manifest.json"
        self.cli("collect",path,plan,manifest)
        result=self.cli("attest","T01",manifest,actor="ci")
        self.assertEqual(result["tasks"]["T01"]["status"],"Review")

    def test_expired(self):
        import yaml
        _,token=self.start()
        path=self.repo/".project/project.yaml"
        p=yaml.safe_load(path.read_text())
        p["tasks"]["T01"]["lease"]["expires"]="2000-01-01T00:00:00+00:00"
        path.write_text(yaml.safe_dump(p))
        self.assertIn("Expired",self.cli("finish","T01",token,fail=True))
        self.assertEqual(self.cli("status")["tasks"]["T01"]["status"],"Blocked")

    def test_decide(self):
        import yaml
        path=self.repo/".project/project.yaml"
        p=yaml.safe_load(path.read_text())
        p["decisions"]["D1"]=dict(owner="lead",question="approve?",due="M1",revision=1,resolution="")
        p["tasks"]["T01"]["decisions"]=["D1"]
        path.write_text(yaml.safe_dump(p))
        self.cli("resolve","D1","no",actor="owner",fail=True)
        s=self.cli("decide","D1","1","reject","unsupported",actor="owner")
        self.assertFalse(s["queue"])
        self.cli("decide","D1","1","approve","stale",actor="owner",fail=True)
        self.assertEqual(self.cli("decide","D1","2","approve","reviewed",actor="owner")["queue"],["T01"])

    def test_dependency_input(self):
        import yaml
        from copy import deepcopy
        path=self.repo/".project/project.yaml"
        p=yaml.safe_load(path.read_text())
        t=deepcopy(p["tasks"]["T01"])
        t.update(deps=["T01"],paths=["src/use.py"])
        p["tasks"]["T02"]=t
        p["baseline"].append("T02")
        path.write_text(yaml.safe_dump(p))
        self.cli("dispatch","T02","other",fail=True)
        directory,token=self.start()
        (directory/"src").mkdir()
        (directory/"src/copy.py").write_text("def copy(x): return bytes(x)\n")
        self.git("add","src",root=directory)
        self.git("commit","-qm","Copy",root=directory)
        sha=self.cli("finish","T01",token)["result"]["revision"]
        log=self.tmp/"fixture"
        log.write_bytes(b"test-fixture")
        manifest=self.tmp/"candidate.json"
        check=dict(run="fixture",result="pass",environment="simulator",artifact=str(log),
                   sha256=hashlib.sha256(log.read_bytes()).hexdigest())
        manifest.write_text(json.dumps(dict(revision=sha,requirements={"FR-01":1},checks={"contract":check})))
        self.cli("attest","T01",manifest,actor="ci")
        self.cli("review","T01",sha,actor="review")
        lease=self.cli("dispatch","T02","other")["result"]
        self.assertEqual(lease["input_commit"],sha)
        work=Path(lease["path"])
        self.assertTrue((work/"src/copy.py").exists())
        (work/"src/use.py").write_text("from .copy import copy\n")
        self.git("add","src",root=work)
        self.git("commit","-qm","Use",root=work)
        self.assertEqual(self.cli("finish","T02",lease["id"])["result"]["paths"],["src/use.py"])
