"""No HTTP access in CI. Exercise GET parsing and the managed gate with a fixture gh."""
import json
import os
import sys
import unittest
from unittest.mock import patch
import yaml

from pm import github
from tests import test_engineering

REPO = "team/project"
SHA = "a"*40
CONFIG = dict(repository=REPO,base_branch="main",workflow_ids=[42],event="pull_request")


def responses(sha=SHA):
    repo = dict(full_name=REPO)
    pr = dict(number=5,state="open",draft=False,head=dict(repo=repo,ref="fix",sha=sha),
              base=dict(repo=repo,ref="main"))
    run = dict(id=500,workflow_id=42,run_number=2,run_attempt=1,status="completed",conclusion="success",
               event="pull_request",head_sha=sha,head_branch="fix",pull_requests=[dict(number=5)],
               repository=repo,head_repository=repo)
    return pr,run


class GitHub(unittest.TestCase):
    def test_proposals_only(self):
        page = [dict(number=1,state="open",title="A",labels=[dict(name="p1")]),dict(pull_request={})]
        with patch.object(github,"get",return_value=[page,[]]):
            result = github.proposals(REPO,"M1")
            self.assertEqual(list(result["proposals"]),["GH-1"])
            self.assertEqual(result["proposals"]["GH-1"]["priority"],"P1")
        for bad in ("--method","foo/../bar","owner/name?ref=x"):
            with self.assertRaises(ValueError):
                github.repository(bad)

    def test_auto(self):
        pr,run = responses()
        pages = [dict(total_count=1,workflow_runs=[run])]
        with patch.object(github,"get",side_effect=[[[pr]],pr,pages,pr]):
            self.assertEqual(github.verify(CONFIG,"auto",SHA)["pr"]["number"],5)
        with patch.object(github,"get",return_value=[[pr,dict(pr,number=6)]]):
            with self.assertRaisesRegex(ValueError,"exactly one"):
                github.verify(CONFIG,"auto",SHA)

    def test_latest_run(self):
        pr,run = responses()
        later = dict(run,id=501,run_number=3,conclusion="failure")
        def verify(runs,final=pr):
            pages = [dict(total_count=len(runs),workflow_runs=runs)]
            with patch.object(github,"get",side_effect=[pr,pages,final]):
                return github.verify(CONFIG,"5",SHA)
        self.assertEqual(verify([run])["runs"][0]["id"],500)
        for runs in ([run,later],[],[dict(run,head_sha="b"*40)],[dict(run,pull_requests=[])],
                     [dict(run,event="push")],[dict(run,status="queued")],[dict(run,head_branch="other")]):
            with self.assertRaises(ValueError):
                verify(runs)
        with self.assertRaisesRegex(ValueError,"changed"):
            verify([run],dict(pr,state="closed"))

    def test_pagination_and_push(self):
        pr,run = responses()
        run.update(event="push",pull_requests=[])
        pages = [dict(total_count=1,workflow_runs=[run])]
        with patch.object(github,"get",side_effect=[pr,pages,pr]):
            self.assertEqual(github.verify(dict(CONFIG,event="push"),5,SHA)["runs"][0]["id"],500)
        with patch.object(github,"get",return_value=pages):
            self.assertEqual(github.inspect_runs(REPO,SHA)[0]["head_sha"],SHA)
            pages[0]["total_count"] = 2
            with self.assertRaisesRegex(ValueError,"Incomplete"):
                github.inspect_runs(REPO,SHA)

    def test_pr_binding(self):
        pr,_ = responses()
        for bad in (dict(pr,draft=True),dict(pr,state="closed"),dict(pr,head=dict(pr["head"],repo=None))):
            with patch.object(github,"get",return_value=bad), self.assertRaises(ValueError):
                github.verify(CONFIG,"5",SHA)


class ManagedGitHub(unittest.TestCase):
    cli = test_engineering.Managed.cli
    git = test_engineering.Managed.git
    setUp = test_engineering.Managed.setUp
    start = test_engineering.Managed.start

    def test_gate(self):
        state = self.repo/".project/project.yaml"
        project = yaml.safe_load(state.read_text())
        project["github"] = CONFIG
        state.write_text(yaml.safe_dump(project))
        path,lease = self.start()
        (path/"src").mkdir()
        (path/"src/copy.py").write_text("def copy(x): return bytes(x)")
        sha = self.cli("finish","T01",lease,"commit-scoped")["result"]["revision"]
        plan = self.tmp/"plan"
        manifest = self.tmp/"manifest"
        check = dict(environment="simulator",argv=[sys.executable,"-c","print('fixture')"])
        plan.write_text(json.dumps(dict(revision=sha,requirements={"FR-01":1},checks=dict(contract=check))))
        self.cli("collect",path,plan,manifest)
        self.cli("attest","T01",manifest,actor="ci",fail=True)
        self.cli("github-attest","T01",manifest,"5",actor="review",fail=True)
        pr,run = responses(sha)
        stub = self.tmp/"gh"
        stub.write_text(f"""#!{sys.executable}
import sys,json
assert sys.argv[1:6]==['api','--hostname','github.com','--method','GET']
if 'pulls/' in sys.argv[-1]:
    print(json.dumps({pr!r}))
else:
    print(json.dumps([dict(total_count=1,workflow_runs=[{run!r}])]))
""")
        stub.chmod(0o700)
        with patch.dict(os.environ,PATH=str(self.tmp)+os.pathsep+os.environ["PATH"]):
            data = self.cli("github-attest","T01",manifest,"5",actor="ci")
            self.assertEqual(data["result"]["github"]["runs"][0]["id"],500)
            self.assertEqual(data["tasks"]["T01"]["state"],"Review")
