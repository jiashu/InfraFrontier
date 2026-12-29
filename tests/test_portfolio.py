import unittest
import yaml
from tests import test_engineering


class Portfolio(unittest.TestCase):
    def setUp(self):
        def managed():
            obj = test_engineering.Managed()
            obj.setUp()
            self.addCleanup(obj.doCleanups)
            return obj
        self.a,self.b = managed(),managed()
        self.path = self.a.tmp/"portfolio.yaml"
        self.spec = dict(projects={"one":"repo","two":str(self.b.repo)},capacity={"agents":1})

    def plan(self,fail=False):
        self.path.write_text(yaml.safe_dump(self.spec))
        return self.a.cli("fleet","plan",self.path,fail=fail)

    def test_capacity(self):
        self.assertEqual(len(self.plan()["batch"]),1)
        self.a.start()
        result = self.plan()
        self.assertEqual(result["running"],["one/T01"])
        self.assertEqual(result["batch"],[])
        self.assertEqual(result["performance"]["overall"]["attempts"],1)

    def test_gates(self):
        self.spec["capacity"]["agents"]=2
        self.spec["requires"]={"one/T01":["two/T01"]}
        self.assertEqual(self.plan()["batch"],["two/T01"])
        self.spec["requires"]["two/T01"]=["one/T01"]
        self.assertIn("cycle",self.plan(True))
        self.spec["requires"]={"one/T01":["unknown"]}
        self.assertIn("dependency",self.plan(True))

    def test_run(self):
        import sys,os
        from unittest.mock import patch
        binary=self.a.tmp/"codex"
        binary.write_text(f"#!{sys.executable}\n"+"""import sys,pathlib
if sys.argv[1]=="login":sys.exit()
sys.stdin.read()
pathlib.Path('src').mkdir()
pathlib.Path('src/copy.py').write_text('x=1')
print('{"type":"turn.completed"}')
""")
        binary.chmod(0o700)
        cfg=dict(execution=dict(routes={"T01":"codex"}),runtimes=dict(codex=dict(enabled=True)))
        for obj in (self.a,self.b):
            (obj.repo/".project/runtimes.yaml").write_text(yaml.safe_dump(cfg))
        self.spec["routes"]=["one/T01","two/T01"]
        self.spec["capacity"]["agents"]=2
        self.plan()
        with patch.dict(os.environ,PATH=str(self.a.tmp)+os.pathsep+os.environ["PATH"]):
            result=self.a.cli("fleet","run",self.path)
            self.assertFalse(result["failed"])
            self.assertEqual(len(result["projects"]),2)
            self.assertEqual(self.a.cli("fleet","run",self.path)["batch"],[])
        status=self.a.cli("fleet","status",self.path)
        self.assertEqual(status["journals"]["one"]["state"],"returned")
        self.assertEqual(status["performance"]["overall"]["submitted"],2)

    def test_concurrent(self):
        import fcntl
        self.spec["routes"]=["one/T01"]
        self.plan()
        with (self.a.repo/".project/.fleet.lock").open("w") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            self.a.cli("fleet","run",self.path,fail=True)
        self.assertFalse(self.plan()["running"])
