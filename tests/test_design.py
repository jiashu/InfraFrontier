import unittest
from tests import test_architecture


class Design(unittest.TestCase):
    cli=test_architecture.Architecture.cli
    git=test_architecture.Architecture.git
    add=test_architecture.Architecture.add
    setUp=test_architecture.Architecture.setUp
    architecture=test_architecture.Architecture.architecture

    def design(self):
        self.architecture()
        self.cli("enroll","designer","design-reviewer",self.tmp/"designer",actor="owner")
        self.add("H","hld",dict(component="runtime",interactions="client calls copy"),
                 deps=[("A",1)],reviewer="designer")
        self.interface=dict(component="runtime",operations=[dict(name="copy",parameters="bytes",
                              returns="bytes",errors="MemoryError")])
        self.add("I","interface",self.interface,deps=[("H",1)],reviewer="designer")
        self.add("L","lld",dict(component="runtime",algorithm="copy",data="bytes",states="allocated",
                 sequence="copy then return",failure="raise",verification="mutate",paths=["src/copy.py"]),
                 deps=[("I",1),("H",1)],reviewer="designer")
        self.cli("design","bind","T01","L",actor="owner")

    def test_contract(self):
        self.cli("design","validate",fail=True)
        self.design()
        self.cli("design","validate")
        self.assertEqual(self.cli("design","propose-tasks","L")["result"]["paths"],["src/copy.py"])
        self.assertIn("copy",self.cli("design","interfaces","L")["result"]["I"])
        self.interface["operations"][0]["returns"]="memoryview"
        self.add("I","interface",self.interface,rev=2,deps=[("H",1)],reviewer="designer")
        self.assertEqual(self.cli("design","compatibility","I",1,2)["result"]["breaking"],["copy"])
        self.cli("dispatch","T01","worker",fail=True)
        self.cli("design","validate",fail=True)
