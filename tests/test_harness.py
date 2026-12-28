from pathlib import Path
import unittest, tempfile, subprocess, json, sys
from pm.actions import apply, project
from pm.model import snapshot
from pm.render import render

def advance(p,i,finish=True):
    t=p["tasks"][i]
    apply(p,"start",i,"",False)
    apply(p,"submit",i,"demo-"+i,False)
    apply(p,"verify",i,dict(revision=t["revision"],checks={c:"simulated/"+i+"/"+c for c in t["checks"]}),False)
    if finish:
        apply(p,"review",i,"independent verifier",False)
        if t["high"]:
            apply(p,"approve",i,"",True)

def sample():
    p=project("Transfer pilot",True)
    for i in ("T01","T02","T03"):
        advance(p,i)
    advance(p,"T04",False)
    apply(p,"start","T05","",False)
    return p

class Pilot(unittest.TestCase):
    def setUp(self):
        self.p=project("Test",True)

    def test_lifecycle(self):
        p=self.p
        for n in range(1,8):
            advance(p,f"T{n:02}")
        self.assertEqual(snapshot(p)["tasks"]["T08"]["status"],"Blocked")
        apply(p,"resolve","D-08","agreed",True)
        self.assertIn("Requires T10",snapshot(p)["tasks"]["T11"]["reasons"])
        apply(p,"resolve","D-07","joint",True)
        for n in range(8,12):
            advance(p,f"T{n:02}")
        self.assertEqual(snapshot(p)["done"],11)
        apply(p,"reopen","D-07","changed contract",True)
        s=snapshot(p)
        self.assertEqual(s["done"],7)
        self.assertFalse(s["tasks"]["T11"]["evidence"])
        self.assertFalse(s["batch"])

    def test_waiting_is_not_a_blocker(self):
        s=snapshot(self.p)
        self.assertEqual(s["tasks"]["T02"]["status"],"Backlog")
        self.assertEqual(s["tasks"]["T08"]["status"],"Blocked")
        self.assertEqual(s["tasks"]["T09"]["status"],"Blocked")
        for i in ("D-07","D-08"):
            apply(self.p,"resolve",i,"approved",True)
        self.p["milestones"]["M1"]["due"]="2099-01-01"
        self.assertEqual(snapshot(self.p)["milestones"]["M1"]["health"],"Open")

    def test_permissions(self):
        for op in ("priority","commit","approve","capacity","revise","resolve"):
            with self.assertRaises(ValueError):
                apply(self.p,op,"T01","P0",False)

    def test_dependency_validation(self):
        for dep in ("unknown","T02"):
            self.p["tasks"]["T01"]["deps"]=[dep]
            with self.assertRaises(ValueError):
                snapshot(self.p)

    def test_batch_and_conflicts(self):
        p=self.p
        advance(p,"T01")
        s=snapshot(p)
        self.assertEqual(s["queue"],["T02","T03","T04"])
        self.assertEqual(s["batch"],["T02","T03"])
        self.assertEqual(s["tasks"]["T02"]["effective"],"P0")
        p["tasks"]["T03"]["paths"]=["src/simulator"]
        self.assertEqual(snapshot(p)["batch"],["T02","T04"])
        apply(p,"start","T02","",False)
        self.assertIn("Write conflict T02",snapshot(p)["tasks"]["T03"]["reasons"])
        apply(p,"start","T04","",False)
        self.assertEqual(snapshot(p)["free"]["agents"],0)

    def test_evidence(self):
        p=self.p
        apply(p,"start","T01","",False)
        apply(p,"submit","T01","a",False)
        for rev,checks in (("b",{"contract":"ok"}),("a",{})):
            with self.assertRaises(ValueError):
                apply(p,"verify","T01",dict(revision=rev,checks=checks),False)
        apply(p,"verify","T01",dict(revision="a",checks={"contract":"artifact"}),False)
        with self.assertRaises(ValueError):
            apply(p,"review","T01","architecture lead",False)

    def test_cli_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            def run(*args,ok=True):
                r=subprocess.run([sys.executable,"infrafrontier","--root",tmp,"--json",*args],text=True,capture_output=True)
                self.assertEqual(r.returncode==0,ok,r.stderr)
                return json.loads(r.stdout) if ok else None
            run("init","--demo")
            s=run("task","start","T01")
            run("task","start","T01",ok=False)
            run("task","priority","T01","P3",ok=False)
            self.assertEqual(run("status")["version"],s["version"])
            root=Path(tmp)/".project"
            run("--owner-key",str(root/"owner.key"),"task","priority","T01","P3")
            self.assertEqual(run("status")["tasks"]["T01"]["priority"],"P3")
            self.assertIn("Accepted 0/11",(root/"reports/daily.md").read_text())
            self.assertIn('"status": "Running"',(root/"reports/index.html").read_text())

    def test_iteration_and_progress(self):
        from pm.render import report
        p=sample()
        s=snapshot(p)
        self.assertEqual(s["iteration"]["done"],3)
        self.assertIn("Accepted transitions 3",report(s,"weekly"))
        with self.assertRaises(ValueError):
            apply(p,"iteration","week",{"hours":1,"tasks":["T05"]},True)
        self.assertEqual(s["free"]["reviewers"],0)

    def test_escape(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=sample()
            p["name"]="</script><script>alert(1)</script>"
            render(Path(tmp),dict(snapshot(p),source="test"))
            html=(Path(tmp)/"reports/index.html").read_text()
            self.assertNotIn(p["name"],html)

if __name__=="__main__":
    unittest.main()
