import unittest
from tests import test_registry


class Reviews(unittest.TestCase):
    cli = test_registry.Registry.cli
    git = test_registry.Registry.git
    document = test_registry.Registry.document

    def setUp(self):
        test_registry.Registry.setUp(self)
        for who in ("ann","bob","lead"):
            self.cli("enroll",who,"architecture-reviewer",self.tmp/who,actor="owner")
        self.cli("artifact","register",self.document(),actor="owner")

    def submit(self,rev=1):
        return self.cli("artifact","submit","ARCH-001",rev,"ann","bob",actor="owner")["result"]["id"]

    def test_roundtrip(self):
        rid=self.submit()
        note=self.tmp/"note.yaml"
        note.write_text("reason: Missing limits")
        self.cli("reviews","request-changes",rid,note,actor="ann")
        self.cli("artifact","revise","ARCH-001",self.document(rev=2),actor="owner")
        self.cli("reviews","approve",rid,1,actor="bob",fail=True)
        rid=self.submit(2)
        self.cli("reviews","approve",rid,1,actor="ann",fail=True)
        self.cli("reviews","approve",rid,2,actor="ann")
        note.write_text("text: Check scope\nblocking: true\nstart: 1\nend: 1")
        self.cli("reviews","comment",rid,note,actor="bob")
        self.cli("reviews","approve",rid,2,actor="ann",fail=True)
        self.cli("reviews","resolve",rid,"C1",actor="ann",fail=True)
        self.cli("reviews","resolve",rid,"C1",actor="bob")
        self.cli("reviews","approve",rid,2,actor="bob")
        self.assertEqual(len(self.cli("reviews","pending")["result"]),1)
        review=self.cli("reviews","approve",rid,2,actor="ann")["result"]
        self.assertEqual(review["status"],"approved")
        self.assertEqual(review["sha256"],review["events"][-1]["sha256"])
        self.cli("artifact","revise","ARCH-001",self.document(rev=3),actor="owner")
        self.assertEqual(self.cli("reviews","show",rid)["result"]["status"],"superseded")

    def test_permissions(self):
        for who in ("lead","review","ci"):
            self.cli("artifact","submit","ARCH-001",1,who,actor="owner",fail=True)
        rid=self.submit()
        self.cli("reviews","approve",rid,1,actor="lead",fail=True)
        self.cli("revoke","bob","retired",actor="owner")
        self.cli("reviews","approve",rid,1,actor="bob",fail=True)
        self.cli("reviews","approve",rid,1,actor="ann",fail=True)

    def test_drift(self):
        rid=self.submit()
        self.cli("reviews","defer",rid,"inspect",actor="ann")
        (self.repo/"docs/ARCH-001.md").write_text("edited")
        self.cli("reviews","approve",rid,1,actor="bob",fail=True)
