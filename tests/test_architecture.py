import unittest
from tests import test_specifications
from pm.architecture import model
from pm.engineering import load


class Architecture(unittest.TestCase):
    cli=test_specifications.Specs.cli
    git=test_specifications.Specs.git
    add=test_specifications.Specs.add
    setUp=test_specifications.Specs.setUp

    def architecture(self):
        self.cli("enroll","architect","architecture-reviewer",self.tmp/"architect",actor="owner")
        self.add("FR-01","functional-requirement",dict(requirement=self.spec))
        self.add("ADR-01","adr",dict(context="mutable input",alternatives=["alias"],decision="copy",
                                      consequences="allocation"),reviewer="architect")
        self.components=[dict(id="client",responsibility="request"),dict(id="runtime",responsibility="copy")]
        self.add("A","architecture",dict(context="byte storage",components=self.components,
                 edges=[{"from":"client","to":"runtime"}],requirements=["FR-01"],decisions=["ADR-01"]),
                 deps=[("FR-01",1),("ADR-01",1)],reviewer="architect")

    def test_model(self):
        self.cli("architecture")
        self.cli("architecture","validate",fail=True)
        self.architecture()
        self.cli("architecture","conformance")
        self.assertIn("n0 --> n1",self.cli("architecture","diagram","A")["result"])
        p=load(self.repo/".project/project.yaml")
        row=p["registry"]["items"]["A"][-1]
        for key,value in [("forbidden",row["metadata"]["edges"]),("decisions",[]),
                          ("edges",[{"from":"client","to":"missing"}])]:
            with self.assertRaises(ValueError):
                model(p,dict(row,metadata={**row["metadata"],key:value}))
        self.add("ADR-01","adr",dict(context="cost",alternatives=["alias"],decision="copy",
                    consequences="cost"),rev=2,reviewer="architect",approve=False)
        self.assertTrue(self.cli("architecture","coverage")["result"]["gaps"])
