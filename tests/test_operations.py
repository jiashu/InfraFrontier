"""Production gates, local telemetry and recovery drills."""
import json
import subprocess
import sys
import unittest
import yaml

from pm.engineering import key_digest
from pm.operations import reviewed_tree
from tests import test_engineering


class Operations(unittest.TestCase):
    setUp = test_engineering.Managed.setUp
    cli = test_engineering.Managed.cli
    git = test_engineering.Managed.git
    start = test_engineering.Managed.start

    def command(self, cmd, code=0):
        result = subprocess.run([sys.executable,str(test_engineering.BASE/"infrafrontier"),
                                 "--root",str(self.repo),cmd],capture_output=True,text=True)
        self.assertEqual(result.returncode,code,result.stderr or result.stdout)
        return result.stdout

    def test_monitor(self):
        _,lease = self.start()
        before = self.cli("status")["version"]
        result = self.cli("health")
        self.assertEqual(result["active_leases"],1)
        self.assertFalse(result["release_check"]["ready"])
        self.command("release-check",2)
        metrics = self.command("metrics")
        self.assertIn("infrafrontier_active_leases 1",metrics)
        self.assertNotIn(lease,metrics)
        self.assertNotIn("T01",metrics)
        self.assertEqual(before,self.cli("status")["version"])
        state = self.repo/".project/project.yaml"
        data = yaml.safe_load(state.read_text())
        data["tasks"]["T01"]["lease"]["expires"]="2000-01-01T00:00:00+00:00"
        state.write_text(yaml.safe_dump(data))
        report = yaml.safe_load(self.command("health",2))
        self.assertEqual(report["expired_leases"],1)
        self.assertIn("expired_leases",report["faults"])

    def test_key_modes(self):
        file = self.tmp/"owner"
        file.chmod(0o644)
        self.assertIn("private",self.cli("task","priority","T01","P1",actor="owner",fail=True))
        file.chmod(0o600)
        (self.tmp/"other").symlink_to(self.tmp/"ci")
        with self.assertRaises(OSError):
            key_digest(self.tmp/"other")
        self.cli("task","priority","T01","P1",actor="owner")

    def test_exact_integration(self):
        base = self.git("rev-parse","HEAD")
        path,lease = self.start()
        (path/"src").mkdir()
        (path/"src/copy.py").write_text("answer=1\n")
        sha = self.cli("finish","T01",lease,"commit-scoped")["result"]["revision"]
        plan = self.tmp/"plan"
        manifest = self.tmp/"manifest"
        check = dict(environment="simulator",argv=[sys.executable,"-c","print('verified')"])
        def collect(folder,revision):
            plan.write_text(json.dumps(dict(revision=revision,requirements={"FR-01":1},
                                            checks={"contract":check})))
            out = self.tmp/(revision+".json")
            self.cli("collect",folder,plan,out)
            return json.loads(out.read_text())
        evidence = collect(path,sha)
        self.cli("attest","T01",self.tmp/(sha+".json"),actor="ci")
        self.cli("review","T01",sha,actor="review")
        self.git("merge","--ff-only",sha)
        manifest.write_text(json.dumps(dict(revision=sha,tasks={"T01":evidence})))
        self.cli("integrate",manifest,actor="ci")
        self.assertTrue(self.cli("release-check")["ready"])
        archive = self.repo/".project/artifacts"/evidence["checks"]["contract"]["sha256"]
        data = archive.read_bytes()
        archive.write_bytes(b"damaged")
        self.command("release-check",2)
        self.assertEqual(yaml.safe_load(self.command("health",2))["invalid_objects"],1)
        archive.write_bytes(data)
        (self.repo/"src/copy.py").write_text("answer=2\n")
        self.git("commit","-qam","Unreviewed follow-up")
        changed = self.git("rev-parse","HEAD")
        self.command("release-check",2)
        # Re-run CI on a detached checkout without coordinator metadata.
        checkout = self.tmp/"integration"
        self.git("worktree","add","--detach",str(checkout),changed)
        manifest.write_text(json.dumps(dict(revision=changed,tasks={"T01":collect(checkout,changed)})))
        self.assertIn("reviewed file",self.cli("integrate",manifest,actor="ci",fail=True))
        # The same second change is legitimate if separately reviewed in dependency order.
        project = yaml.safe_load((self.repo/".project/project.yaml").read_text())
        first = project["tasks"]["T01"]
        project["tasks"]["T02"] = dict(first,deps=["T01"],revision=changed,
                                        lease=dict(first["lease"],input_commit=sha))
        reviewed_tree(self.repo,project,changed)
        self.assertEqual(project["base"],base)
        self.git("update-index","--chmod=+x","src/copy.py")
        self.git("commit","-qm","Unreviewed mode change")
        with self.assertRaisesRegex(ValueError,"reviewed file"):
            reviewed_tree(self.repo,project,self.git("rev-parse","HEAD"))
