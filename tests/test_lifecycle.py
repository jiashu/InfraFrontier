import hashlib
import json
import unittest
from tests import test_design,test_verification
from pm.lifecycle import profile,validate,PROFILES


class Lifecycle(unittest.TestCase):
    cli=test_design.Design.cli
    git=test_design.Design.git
    add=test_design.Design.add
    setUp=test_design.Design.setUp
    architecture=test_design.Design.architecture
    design=test_design.Design.design
    cases=test_verification.Verification.cases
    start=test_verification.Verification.start

    def advance(self,stage,fail=False):
        return self.cli("lifecycle","advance",stage,actor="owner",fail=fail)

    def exercise(self,name):
        self.cli("lifecycle","init",name,actor="owner")
        self.cli("dispatch","T01","worker",fail=True)
        self.advance("planning",True)
        if name=="bugfix":
            self.add("FR-01","functional-requirement",dict(requirement=self.spec))
        else:
            self.design()
        self.cases()
        self.cli("lifecycle","advance","requirements",actor="review",fail=True)
        self.advance("requirements")
        if name!="bugfix":
            self.advance("architecture")
            self.advance("design")
        self.advance("planning")
        path,lease=self.start()
        (path/"src").mkdir()
        (path/"src/copy.py").write_text("copy=bytes\n")
        self.git("add","src",root=path)
        self.git("commit","-qm","copy",root=path)
        sha=self.cli("finish","T01",lease)["result"]["revision"]
        log=self.tmp/"log"
        log.write_bytes(b"fixture")
        check=dict(run="test",result="pass",environment="simulator",artifact=str(log),
                   sha256=hashlib.sha256(log.read_bytes()).hexdigest())
        data=dict(revision=sha,requirements={"FR-01":1},checks={"contract":check})
        manifest=self.tmp/"proof"
        manifest.write_text(json.dumps(data))
        self.cli("attest","T01",manifest,actor="ci")
        self.cli("review","T01",sha,actor="review")
        self.advance("implementation")
        self.advance("verification",True)
        self.cli("verification","record","TC",1,sha,"passed","test",actor="ci")
        self.advance("verification")
        self.git("merge","--ff-only",sha)
        manifest.write_text(json.dumps(dict(revision=sha,tasks={"T01":data})))
        self.cli("integrate",manifest,actor="ci")
        self.advance("integration",True)
        self.cli("enroll","integrator","integration-reviewer",self.tmp/"integrator",actor="owner")
        self.add("INT","integration",dict(revision=sha),deps=[("TC",1)],reviewer="integrator")
        self.advance("integration")
        self.assertTrue(all(g["status"]=="complete" for g in self.cli("lifecycle","gates")["result"].values()))
        manifest.write_text(json.dumps(dict(revision=sha,scenario="pass",monitor="copy",rollback="restore",stop="error")))
        self.cli("release","v1",manifest,actor="release")
        self.cli("close","v1","verified",actor="release")

    def test_feature(self):
        self.exercise("feature")

    def test_bugfix(self):
        self.exercise("bugfix")

    def test_optimization(self):
        self.exercise("optimization")

    def test_custom(self):
        import yaml
        spec=profile("bugfix")
        spec["stages"][0]["optional"]=["srs"]
        f=self.tmp/"flow.yaml"
        f.write_text(yaml.safe_dump(spec))
        self.cli("lifecycle","init",f,actor="owner")
        f.write_text("changed")
        self.cli("lifecycle","validate")
        self.assertEqual(self.cli("status")["tasks"]["T01"]["status"],"Blocked")
        self.cli("lifecycle","except","requirements","requirement","skip",actor="owner",fail=True)
        self.cli("lifecycle","except","requirements","srs","small fix",actor="owner")
        self.assertIn("requirements/srs",self.cli("lifecycle","status")["result"]["exceptions"])

    def test_profiles(self):
        for name in PROFILES:
            validate(profile(name))
        bad=profile("research")
        bad["stages"][-1]["depends_on"]=[]
        with self.assertRaises(ValueError):
            validate(bad)
