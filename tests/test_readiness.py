"""Lifecycle readiness across CLI, API, dashboard and offline reports."""
import html
import json
import os
import re
import subprocess
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

from pm import readiness
from pm.console import Coordinator
from tests import test_lifecycle

class Cases(unittest.TestCase):
    cli = test_lifecycle.Lifecycle.cli
    git = test_lifecycle.Lifecycle.git
    add = test_lifecycle.Lifecycle.add
    setUp = test_lifecycle.Lifecycle.setUp
    design = test_lifecycle.Lifecycle.design
    architecture = test_lifecycle.Lifecycle.architecture
    cases = test_lifecycle.Lifecycle.cases
    start = test_lifecycle.Lifecycle.start

    def view(self):
        return self.cli('lifecycle','readiness')

    def state(self):
        return ((self.repo/'.project/project.yaml').read_bytes(), self.git('rev-parse','HEAD'))

    def login(self, name='auditor'):
        self.service = Coordinator(self.repo)
        auth = self.service.request("session",dict(key=(self.tmp/name).read_text()),"","")
        self.auth = (auth["cookie"],auth["csrf"])

    def read(self):
        return self.service.request("lifecycle/readiness",None,*self.auth)

    def compare(self):
        before = self.state()
        self.login()
        one, two = self.view(), self.read()
        file = self.tmp / ('snapshot'+str(len(list(self.tmp.glob('snapshot*'))))+'.html')
        self.cli("lifecycle","readiness","export",file)
        page = file.read_text()
        three=json.loads(html.unescape(re.search('<pre>(.*?)</pre>',page,re.S)[1]))
        for view in (one,two,three):
            view["snapshot"].pop('generated_at')
        self.assertEqual(one,two)
        self.assertEqual(one,three)
        self.assertEqual(before,self.state())
        self.assertNotIn((self.tmp/"auditor").read_text().strip(),page)
        self.assertNotIn('<script',page)
        subprocess.run(["node",Path(__file__).with_name("readiness.cjs")],
            input=json.dumps(two),text=True,check=True)
        return one

    def test_decision_1(self):
        self.cli("lifecycle","init","feature",actor="owner")
        self.design()
        self.advance("requirements")
        self.advance("architecture")
        self.cli('enroll','designer2','design-reviewer',self.tmp/'designer2',actor='owner')
        self.add("pending","hld",dict(component="runtime",interactions="pending"),
                 deps=[("A",1)],reviewer="designer2",approve=False)
        view=self.view()
        row=next(b for b in view["blockers"] if b["gate"]=="approval")
        self.assertEqual((row["stage"],row["assignee"],row["role"]),("design","designer2","design-reviewer"))
        self.assertEqual(row["refs"][0]["revision"],1)
        self.assertEqual(row["refs"][0]["id"],"pending")
        self.assertIn("review",row["action"])
        self.assertEqual([x["status"] for x in view["stages"][:3]],["complete","complete","blocked"])
        self.login()
        restricted=self.read()
        self.assertNotIn("assignee",restricted["blockers"][0])
        self.assertEqual(restricted["stages"],view["stages"])
        self.login("designer2")
        self.assertEqual(self.read()["blockers"][0]["assignee"],"designer2")
        ref=row["refs"][0]
        self.assertEqual(self.service.request('reviews/'+ref["review_id"],None,*self.auth)["artifact"],"pending")
        self.assertEqual(self.service.request("artifacts/pending/revisions/1",None,*self.auth)["row"]["revision"],1)
        path=self.tmp/"report"
        self.cli("lifecycle","readiness","export",path)
        self.assertIn('href="#ref-',path.read_text())
        self.assertIn('id="ref-',path.read_text())

    def advance(self,stage,fail=False):
        if not fail and stage=="integration":
            self.assertEqual(self.view()["integration"],dict(ready=True,accepted=False))
        result=test_lifecycle.Lifecycle.advance(self,stage,fail)
        if not fail and stage=="integration":
            view=self.compare()
            self.assertEqual(view["integration"],dict(ready=True,accepted=True))
            self.assertEqual(view["production"],dict(status="unknown"))
        return result

    def test_decision_2(self):
        self.cli("lifecycle","init","bugfix",actor="owner")
        self.add("FR-01","functional-requirement",dict(requirement=self.spec))
        original=self.state()
        for _ in range(2):
            self.assertEqual(self.view()["stages"][0]["status"],"ready")
        self.assertEqual(original,self.state())
        self.advance("requirements")
        self.assertEqual(self.view()["stages"][0]["status"],"complete")

    def test_decision_3(self):
        test_lifecycle.Lifecycle.exercise(self,"bugfix")

    def test_parity(self):
        self.cli("lifecycle","init","feature",actor="owner")
        view=self.compare()
        self.assertFalse(view["integration"]["ready"])
        self.assertEqual(view["stages"][0]["status"],"blocked")
        self.assertEqual(view["blockers"][0]["refs"],[])
        self.assertIsNone(view["blockers"][0]["assignee"])
        self.design()
        self.cases()
        self.add("OTHER","business-requirement",dict(requirement=self.spec))
        rid=self.add("FR-01","functional-requirement",dict(requirement=self.spec),rev=2,approve=False)
        self.cli("reviews","approve",rid,2,actor="auditor")
        view=self.view()
        impacts={r["target"]["id"]:r for r in view["impact"]}
        self.assertEqual(len(view["impact"]),len(impacts))
        self.assertTrue({"T01","A","H","L","TC"}<=impacts.keys())
        self.assertNotIn("OTHER",impacts)
        self.assertEqual(impacts["A"]["status"],"stale")
        self.assertEqual(impacts["A"]["previous"]["revision"],1)
        self.assertEqual(impacts["T01"]["status"],"pending_review")
        self.assertEqual(len(impacts["L"]["path"]),4)
        self.assertFalse(view["integration"]["accepted"])
        self.assertEqual(self.cli("reviews","history","FR-01")["result"][0]["approvals"],["auditor"])

    def test_comments_and_defects(self):
        self.cli("lifecycle","init","bugfix",actor="owner")
        self.add("FR-01","functional-requirement",dict(requirement=self.spec))
        self.cases()
        rid=self.add("OTHER","business-requirement",dict(requirement=self.spec),approve=False)
        note=self.tmp/"note"
        note.write_text("text: '<script>untrusted</script>'\nblocking: true")
        self.cli("reviews","comment",rid,note,actor="auditor")
        view=self.compare()
        self.assertEqual(view["comments"][0]["id"],"C1")
        self.assertEqual(view["defects"],[])
        self.assertTrue(view["comments"][0]["blocking"])
        self.cli("reviews","resolve",rid,"C1",actor="auditor")
        self.cli("reviews","approve",rid,1,actor="auditor")
        self.advance("requirements")
        self.advance("planning")
        path,lease=self.start()
        (path/"src").mkdir()
        (path/"src/copy.py").write_text("copy=bytes\n")
        self.git("add","src",root=path)
        self.git("commit","-qm","copy",root=path)
        sha=self.cli("finish","T01",lease)["result"]["revision"]
        self.cli("verification","record","TC",1,sha,"failed","deliberate failure",actor="ci")
        result=self.view()
        self.assertEqual(result["defects"][0]["id"],"TC")
        self.assertEqual(result["coverage"]["passed"],0)

    def test_isolation(self):
        self.cli("lifecycle","init","feature",actor="owner")
        self.login()
        for auth in [("",""),("bogus",""),(self.auth[0],"bad")]:
            with self.assertRaises(PermissionError):
                self.service.request("lifecycle/readiness",None,*auth)
        session=self.service.sessions[self.auth[0]]
        self.service.sessions[self.auth[0]]=(*session[:-1],"unrelated")
        with self.assertRaises(PermissionError): self.read()
        self.service.sessions[self.auth[0]]=session
        def revoke(*args):
            self.service.sessions.clear()
            return {}
        with patch.object(readiness,"project_view",side_effect=revoke):
            with self.assertRaises(PermissionError): self.read()
        self.login()
        with patch.object(readiness,'evidence_version',side_effect=['a','b','b','b']):
            self.assertEqual(self.read()["snapshot"]["evidence_sha256"],"b")
        with patch.object(readiness,'evidence_version',side_effect=['a','b','b','c']):
            with self.assertRaisesRegex(ValueError,"twice"): self.read()
        self.assertRaises(ValueError,self.service.request,"lifecycle/readiness",{},*self.auth)
        dest=self.tmp/"existing"
        dest.write_text("keep")
        link=self.tmp/"symlink"
        link.symlink_to(self.tmp/"none")
        for file in [dest,link,self.repo/"report.html"]:
            self.cli("lifecycle","readiness","export",file,fail=True)
        self.assertEqual(dest.read_text(),"keep")
        self.assertFalse((self.tmp/"none").exists())
        self.assertFalse((self.repo/"report.html").exists())
        (self.repo/".project/project.yaml").write_text("broken: [")
        result=subprocess.run([sys.executable,"infrafrontier","--root",self.repo,"lifecycle","readiness"],capture_output=True)
        self.assertEqual((result.returncode,result.stdout),(1,b""))
        self.assertNotIn(str(self.repo).encode(),result.stderr)

if __name__=="__main__": unittest.main(verbosity=2)
