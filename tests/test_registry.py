import unittest
import yaml
from tests import test_engineering
from pm.engineering import load


class Registry(unittest.TestCase):
    cli = test_engineering.Managed.cli
    git = test_engineering.Managed.git
    setUp = test_engineering.Managed.setUp

    def document(self, key="ARCH-001", rev=1, deps=None, kind="architecture", **extra):
        path="docs/"+key+".md"
        (self.repo/path).write_text(f"# {key} revision {rev}\n")
        self.git("add",path)
        self.git("commit","-qm","Document "+key)
        descriptor=self.tmp/"descriptor.yaml"
        descriptor.write_text(yaml.safe_dump(dict(id=key,type=kind,owner="lead",title=key,
                                                  source=path,revision=rev,dependencies=deps or [],**extra)))
        return descriptor

    def test_history(self):
        f=self.document()
        self.cli("artifact","register",f,fail=True)
        first=self.cli("artifact","register",f,actor="owner")["result"]
        self.cli("artifact","register",f,actor="owner",fail=True)
        f=self.document(rev=2)
        self.cli("artifact","validate",fail=True)
        self.cli("artifact","revise","ARCH-001",f,actor="owner")
        self.assertTrue(self.cli("artifact","validate")["result"]["valid"])
        self.assertIn("+#", self.cli("artifact","diff","ARCH-001","1","2")["result"])
        self.assertEqual(self.cli("artifact","export","ARCH-001","1")["result"],"# ARCH-001 revision 1\n")
        self.assertEqual(len(self.cli("artifact","history","ARCH-001")["result"]),2)
        (self.repo/".project/artifacts"/first["sha256"]).write_text("modified")
        self.cli("artifact","validate",fail=True)

    def test_links(self):
        ref=lambda k:[dict(id=k,revision=1)]
        self.cli("artifact","register",self.document("A"),actor="owner")
        self.cli("artifact","register",self.document("B",deps=ref("A")),actor="owner")
        self.cli("artifact","revise","A",self.document("A",2,ref("B")),actor="owner",fail=True)
        self.cli("artifact","register",self.document("C",deps=ref("X")),actor="owner",fail=True)

    def test_upgrade(self):
        path=self.repo/".project/project.yaml"
        state=load(path)
        state.pop("registry")
        path.write_text(yaml.safe_dump(state))
        before=path.read_bytes()
        self.cli("artifact","migrate","preview")
        self.assertEqual(before,path.read_bytes())
        cmd=("artifact","migrate","apply")
        self.cli(*cmd,fail=True)
        result=self.cli(*cmd,actor="owner")["result"]
        from pathlib import Path
        self.assertEqual(Path(result["backup"]).read_bytes(),before)
        self.cli(*cmd,actor="owner")
        self.assertEqual(self.cli("artifact","list")["result"],[])
