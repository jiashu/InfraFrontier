import json
import unittest
import yaml
from pm.console import Coordinator
from pm.engineering import load
from pm.identity import check
from tests import test_engineering


class Binding(unittest.TestCase):
    cli=test_engineering.Managed.cli
    git=test_engineering.Managed.git
    setUp=test_engineering.Managed.setUp

    def test_upgrade(self):
        file=self.repo/".project/project.yaml"
        old=load(file)
        del old["project_id"]
        file.write_text(yaml.safe_dump(old))
        preview=self.cli("project","identity")
        self.assertIsNone(preview["project_id"])
        self.cli("project","migrate",preview["fingerprint"],fail=True)
        self.cli("project","migrate","wrong",actor="owner",fail=True)
        self.assertEqual(old,load(file))
        upgraded=self.cli("project","migrate",preview["fingerprint"],actor="owner")
        self.assertTrue(upgraded["bound_evidence"])
        self.assertEqual(self.cli("status")["project_id"],upgraded["project_id"])
        self.assertEqual(load(file)["tasks"],old["tasks"])
        test_engineering.Managed.test_worker_and_collection(self)
        data=json.loads((self.tmp/"manifest.json").read_text())
        self.assertEqual(data["project_id"],upgraded["project_id"])
        for bad in ({},dict(project_id="other")):
            with self.assertRaises(ValueError):
                check(upgraded,bad)

    def test_parallel(self):
        first=self.repo
        original=self.tmp
        first_id=self.cli("project","identity")["project_id"]
        first_session=Coordinator(first)
        login=first_session.request("session",dict(key=(original/"review").read_text()),"","")
        test_engineering.Managed.setUp(self)
        other=self.cli("project","identity")
        self.assertNotEqual(first_id,other["project_id"])
        with self.assertRaises(PermissionError):
            Coordinator(self.repo).request("project",None,login["cookie"],login["csrf"])
        with self.assertRaises(ValueError):
            check(other,dict(project_id=first_id))
        from pm.engineering import role
        with self.assertRaises(ValueError):
            role(load(self.repo/".project/project.yaml"),original/"ci","ci")
        with self.assertRaises(PermissionError):
            Coordinator(self.repo).request("session",dict(key=(original/"review").read_text()),"","")
