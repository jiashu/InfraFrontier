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
