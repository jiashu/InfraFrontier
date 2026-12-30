import hashlib
import json
import unittest
from tests import test_specifications,test_engineering


class Verification(unittest.TestCase):
    cli=test_specifications.Specs.cli
    git=test_specifications.Specs.git
    add=test_specifications.Specs.add
    setUp=test_specifications.Specs.setUp
    start=test_engineering.Managed.start

    def cases(self):
        self.cli("enroll","qa","verification-reviewer",self.tmp/"qa",actor="owner")
        self.add("TS","test-specification",dict(strategy="Independent byte comparison"),
                 deps=[("FR-01",1)],reviewer="qa")
        self.case=dict(requirement="FR-01",task="T01",check="contract",environment="simulator",
                       procedure="Mutate source",expected="Copy unchanged")
        self.add("TC","test-case",self.case,deps=[("TS",1)],reviewer="qa")

    def test_results(self):
        self.add("FR-01","functional-requirement",dict(requirement=self.spec))
        self.assertEqual(self.cli("verification","coverage")["result"]["specified"],0)
        self.cases()
        path,token=self.start()
        (path/"src").mkdir()
        (path/"src/copy.py").write_text("copy = bytes\n")
        self.git("add","src",root=path)
        self.git("commit","-qm","copy",root=path)
        sha=self.cli("finish","T01",token)["result"]["revision"]
        cmd=("verification","record","TC",1,sha)
        self.cli(*cmd,"skipped","no device",actor="ci")
        self.assertEqual(self.cli("verification","coverage")["result"]["executed"],0)
        self.cli(*cmd,"failed","bad copy",actor="ci")
        self.assertIn("TC",self.cli("verification","defects")["result"])
        self.cli(*cmd,"passed","run-1",actor="ci",fail=True)
        log=self.tmp/"log"
        log.write_bytes(b"ok")
        check=dict(run="run-1",result="pass",environment="simulator",artifact=str(log),
                   sha256=hashlib.sha256(log.read_bytes()).hexdigest())
        data=dict(revision=sha,requirements={"FR-01":1},checks={"contract":check})
        manifest=self.tmp/"proof"
        manifest.write_text(json.dumps(data))
        self.cli("attest","T01",manifest,actor="ci")
        self.cli("review","T01",sha,actor="review")
        self.git("merge","--ff-only",sha)
        manifest.write_text(json.dumps(dict(revision=sha,tasks={"T01":data})))
        self.cli("integrate",manifest,actor="ci",fail=True)
        self.cli(*cmd,"passed","other-run",actor="ci",fail=True)
        self.cli(*cmd,"passed","run-1",actor="ci")
        self.cli("integrate",manifest,actor="ci")
        self.assertTrue(self.cli("verification","report")["result"]["ready"])
        self.add("TC","test-case",self.case,rev=2,deps=[("TS",1)],reviewer="qa")
        self.assertEqual(self.cli("verification","report")["result"]["cases"]["TC"],"stale")
        self.cli("integrate",manifest,actor="ci",fail=True)
