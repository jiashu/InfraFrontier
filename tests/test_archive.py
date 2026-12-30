from pathlib import Path
import tempfile
import unittest
from examples.reference.demo import demo
from tests import test_engineering
from pm.engineering import load,role


class Archive(unittest.TestCase):
    cli = test_engineering.Managed.cli

    def test_drill(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.tmp = Path(tmp)/"ref"
            demo(self.tmp)
            self.repo = self.tmp/"project"
            descriptor = self.tmp/"example.yaml"
            descriptor.write_text("id: A\ntitle: Example\ntype: architecture\nowner: lead\nrevision: 1\nsource: docs/templates/architecture.md\n")
            row = self.cli("artifact","register",descriptor,actor="owner")["result"]
            folder = self.tmp/"capsule"
            self.cli("backup",folder,actor="ci",fail=True)
            result = self.cli("backup",folder,actor="owner")
            self.assertEqual(folder.stat().st_mode&0o777,0o700)
            self.assertFalse((folder/"owner.key").exists())
            self.cli("restore-check",folder,"wrong",fail=True)
            args = ("restore-check",folder,result["manifest_sha256"])
            self.assertTrue(self.cli(*args)["verified"])
            original=self.repo
            self.repo=self.tmp/"unrelated"
            self.cli("init","Same name")
            self.assertIn("another project",self.cli(*args,fail=True))
            self.repo=original
            self.assertEqual((folder/row["sha256"]).read_bytes(),
                             (self.repo/row["source"]).read_bytes())
            (folder/"objects.pack").write_bytes(b"bad")
            self.cli(*args,fail=True)


class Identity(unittest.TestCase):
    cli = test_engineering.Managed.cli
    git = test_engineering.Managed.git
    setUp = test_engineering.Managed.setUp

    def test_rotate_revoke(self):
        key=self.tmp/"new"
        self.cli("rotate","ci",key,fail=True)
        self.cli("rotate","ci",key,actor="owner")
        project=load(self.repo/".project/project.yaml")
        self.assertEqual(role(project,key,"ci"),"ci")
        with self.assertRaises(ValueError):
            role(project,self.tmp/"ci","ci")
        self.cli("revoke","ci","retired",actor="owner")
        self.cli("enroll","ci","review",self.tmp/"other",actor="owner",fail=True)
        from pm.operations import assess
        self.assertIn("missing_roles",assess(self.repo,load(self.repo/".project/project.yaml"))["faults"])
