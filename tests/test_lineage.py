import unittest
from tests import test_design


class Lineage(unittest.TestCase):
    cli=test_design.Design.cli
    git=test_design.Design.git
    add=test_design.Design.add
    setUp=test_design.Design.setUp
    architecture=test_design.Design.architecture
    design=test_design.Design.design

    def test_invalidation(self):
        self.design()
        self.add("OTHER","business-requirement",dict(requirement=self.spec))
        preview=self.cli("impact","FR-01",1)["result"]
        self.assertEqual(preview["tasks"],["T01"])
        self.assertEqual(set(preview["artifacts"]),{"A","H","I","L"})
        self.assertIn("FR-01",self.cli("trace","backward","task:T01")["result"])
        self.assertIn("task:T01",self.cli("trace","matrix")["result"]["FR-01"])
        for suffix in ("csv","json","html"):
            output=self.tmp/("trace."+suffix)
            self.cli("trace","export",output)
            self.assertIn("FR-01",output.read_text())
        rid=self.add("FR-01","functional-requirement",dict(requirement=self.spec),rev=2,approve=False)
        self.assertEqual(self.cli("status")["tasks"]["T01"]["status"],"Blocked")
        self.cli("dispatch","T01","worker",fail=True)
        self.cli("reviews","approve",rid,2,actor="auditor")
        self.assertIn("sha256",self.cli("impact","compare","FR-01",1,2)["result"]["changed"])
        for key in ("A","H","I","L"):
            self.assertEqual(self.cli("artifact","show",key)["result"]["status"],"invalidated")
        self.assertEqual(self.cli("artifact","show","OTHER")["result"]["status"],"approved")
        self.cli("dispatch","T01","worker",fail=True)
