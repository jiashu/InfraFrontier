"""Project-independent planning, configuration and risk controls."""
from pathlib import Path
import subprocess
import tempfile
import unittest

from pm.actions import project, task
from pm.engineering import HOME, baseline, bootstrap, load, scope
from pm.model import snapshot
from pm.scorecard import compare


class GenericProject(unittest.TestCase):
    def test_default_is_empty_and_neutral(self):
        p=project("A new project")
        self.assertEqual(p["capacity"],{"agents":2,"reviewers":1})
        self.assertFalse(p["tasks"] or p["decisions"])
        self.assertEqual(task("Check","milestone","worker")["component"],"general")
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            self.assertEqual(bootstrap(root)["component"],"general")
            self.assertFalse((root/".agents/skills/verify-async-protocol").exists())
            policy=load(root/".engineering/policy.yaml")
            self.assertFalse(policy["critical"] or policy["forbidden_imports"])

    def test_software_only_project(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            bootstrap(root,"serving")
            def git(*args):
                subprocess.run(["git","-C",tmp,*args],check=True,capture_output=True)
            git("init","-q")
            git("add",".")
            git("-c","user.name=Test","-c","user.email=test@example.invalid","commit","-qm","Setup")
            p=project("Serving")
            baseline(root,p,load(HOME/"examples/serving/baseline.yaml"))
            s=snapshot(p)
            self.assertEqual(s["batch"],["quota"])
            self.assertNotIn("devices",s["capacity"])
            self.assertEqual(s["tasks"]["quota"]["component"],"serving")
            self.assertTrue(s["tasks"]["quota"]["high"])
            p["policy"]["r4_environments"]=["staging","ci"]
            scope(p,"quota")
            p["policy"]["r4_environments"]=["hardware"]
            with self.assertRaisesRegex(ValueError,"hardware"):
                scope(p,"quota")

    def test_existing_hardware_policy_remains_enforced(self):
        t=task("Qualify","one","team",risk="R4",autonomy="L2",high=True,requirements=["req"],
               paths=["lib/"],budget={"attempts":1,"minutes":10})
        policy=load(HOME/"policies/default.yaml")
        del policy["r4_environments"]
        checks={"test":"ci"}
        p=dict(tasks={"work":t},policy=policy,requirements={"req":{"checks":checks}})
        with self.assertRaisesRegex(ValueError,"hardware"):
            scope(p,"work")
        checks["test"]="hardware"
        with self.assertRaisesRegex(ValueError,"device capacity"):
            scope(p,"work")
        t["needs"]["devices"]=1
        scope(p,"work")

    def test_software_only_scorecard(self):
        data=load(HOME/"evaluations/simulated.yaml")
        for row in data["cohorts"].values():
            row.pop("hardware")
            row.pop("device_hours")
            row["environment"]="ci"
        self.assertNotIn("device_hours",compare(data)["manual"]["per_change"])
        data["cohorts"]["simulated"]["environment"]="staging"
        with self.assertRaisesRegex(ValueError,"environment"):
            compare(data)
