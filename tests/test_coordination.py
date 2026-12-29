"""Exercise mixed worker routing and recover a periodic draft from a stopped adapter."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch
import yaml

from pm.engineering import coordination_id
from tests import test_engineering, test_runtimes


class Coordination(unittest.TestCase):
    cli = test_runtimes.Runtimes.cli
    git = test_runtimes.Runtimes.git
    setUp = test_runtimes.Runtimes.setUp
    configure = test_runtimes.Runtimes.configure

    def codex(self,body):
        binary = self.tmp/"codex"
        binary.write_text(f"#!{sys.executable}\n"+"""import sys,json,pathlib,time
if sys.argv[1:]==['login','status']:
    sys.exit(0)
prompt=sys.stdin.read()
pathlib.Path('src').mkdir()
"""+body+"\nprint(json.dumps(dict(type='turn.completed')))\n")
        binary.chmod(0o700)
        env = patch.dict(os.environ, PATH=str(self.tmp)+os.pathsep+os.environ["PATH"])
        env.start()
        self.addCleanup(env.stop)

    def another(self):
        path = self.repo/".project/project.yaml"
        project = yaml.safe_load(path.read_text())
        project["tasks"]["T02"] = dict(project["tasks"]["T01"],paths=["src/other.py"])
        project["baseline"].append("T02")
        path.write_text(yaml.safe_dump(project))

    def test_mixed(self):
        self.another()
        self.codex("""assert 'T02' in prompt and 'preserve shape' in prompt
pathlib.Path('src/other.py').write_text('value=1')""")
        note = self.tmp/"note"
        note.write_text("preserve shape")
        self.cli("guidance","FR-01","1",note,fail=True)
        self.cli("guidance","FR-01","2",note,actor="owner",fail=True)
        self.cli("guidance","FR-01","1",note,actor="owner")
        self.configure(routes={"T01":"native","T02":"codex"})
        version = self.cli("status")["version"]
        self.assertEqual(set(self.cli("coordinate","plan")["next"]),{"T01","T02"})
        self.assertEqual(self.cli("status")["version"],version)
        result = self.cli("coordinate","run")
        self.assertFalse(result["failed"])
        self.assertEqual(result["states"],{"T01":"Verification","T02":"Verification"})
        self.assertEqual(self.cli("coordinate","run")["results"],{})
        self.cli("change","propose","CR",test_engineering.EX/"change.yaml")
        self.cli("change","approve","CR","1",actor="owner")
        self.assertEqual(self.cli("status")["guidance"],{})

    @unittest.skipUnless(importlib.util.find_spec("deepseek_harness"),"install requirements-dsh.txt")
    def test_native_and_dsh(self):
        self.another()
        self.server.route_by_task = True
        self.configure(routes={"T01":"dsh","T02":"native"})
        result = self.cli("coordinate","run")
        self.assertEqual(result["states"],{"T01":"Verification","T02":"Verification"})
        self.assertEqual(result["results"]["T01"]["paths"],["src/copy.py"])
        self.assertEqual(result["results"]["T02"]["paths"],["src/other.py"])

        # Simulate different review outcomes to verify routing, independent of model quality.
        self.cli("task","reject","T02","simulated rejection",actor="owner")
        candidate = result["results"]["T01"]["revision"]
        checkout = self.cli("status")["tasks"]["T01"]["lease"]["path"]
        plan,manifest = self.tmp/"checks",self.tmp/"manifest"
        code = 'import runpy; f=runpy.run_path("src/copy.py")["copy"]; assert f(bytearray(b"x"))==b"x"'
        check = dict(environment="simulator",argv=[sys.executable,"-c",code])
        plan.write_text(json.dumps(dict(revision=candidate,requirements={"FR-01":1},checks={"contract":check})))
        self.cli("collect",checkout,plan,manifest)
        self.cli("attest","T01",manifest,actor="ci")
        self.cli("review","T01",candidate,actor="review")
        self.configure(routes={"T02":["native","dsh"]},minimum_outcomes=1)
        self.assertEqual(self.cli("coordinate","plan")["routes"]["T02"],"dsh")
        self.assertEqual(self.cli("performance")["overall"]["acceptance_rate"],0.5)

    def test_guidance_lifecycle(self):
        note = self.tmp/"note"
        note.write_text("x"*2001)
        self.cli("guidance","FR-01","1",note,actor="owner",fail=True)
        note.write_text("Allow empty inputs")
        self.cli("guidance","FR-01","1",note,actor="owner")
        self.cli("guidance","FR-01","1","-",actor="owner")
        self.assertFalse(self.cli("status")["guidance"])
        self.cli("dispatch","T01","worker")
        self.cli("guidance","FR-01","1",note,actor="owner",fail=True)

    def test_limits(self):
        self.another()
        self.server.route_by_task = True
        self.configure(routes={"T02":"native","T01":"missing"})
        self.cli("coordinate","run",fail=True)
        self.assertEqual(self.cli("status")["tasks"]["T02"]["attempt"],0)
        self.configure(routes={"T02":"native","T01":"native"},max_tasks_per_run=1)
        self.assertEqual(len(self.cli("coordinate","run")["results"]),1)
        self.assertEqual(len(self.cli("coordinate","run")["results"]),1)

    def test_stale_plan(self):
        state = yaml.safe_load((self.repo/".project/project.yaml").read_text())
        token = coordination_id(state)
        self.cli("change","propose","CR",test_engineering.EX/"change.yaml")
        self.cli("change","approve","CR","1",actor="owner")
        self.assertIn("changed",self.cli("dispatch","T01","agent","",token,fail=True))
        self.assertEqual(self.cli("status")["tasks"]["T01"]["attempt"],0)

    def test_snapshot_recovery(self):
        self.another()
        self.codex("""pathlib.Path('src/copy.py').write_text('draft=1')
time.sleep(3)
pathlib.Path('src/copy.py').write_text('broken')
sys.exit(1)""")
        self.configure(routes={"T01":"codex","T02":"native"},checkpoint_seconds=1,
                       max_parallel_tasks=1,max_tasks_per_run=2)
        result = subprocess.run([sys.executable,str(test_engineering.BASE/"infrafrontier"),
            "--root",str(self.repo),"--json","coordinate","run"],capture_output=True,text=True)
        self.assertEqual(result.returncode,2,result.stderr)
        report = json.loads(result.stdout)
        self.assertTrue(report["failed"])
        self.assertEqual(report["states"],{"T01":"Running","T02":"Ready"})
        info = self.cli("runtime","diagnose","T01")
        self.assertEqual(info["snapshot"]["paths"],["src/copy.py"])
        history = self.cli("runtime","history","T01")
        self.assertEqual(sum(e["action"]=="checkpoint" for e in history["events"]),1)
        self.cli("recover","T01","confirmed stop",actor="owner")
        self.cli("handoff","T01",info["lease"],"restore draft",info["snapshot"]["sha256"],actor="owner")
        fresh = self.cli("dispatch","T01","other")["result"]
        self.assertEqual((Path(fresh["path"])/"src/copy.py").read_text(),"draft=1")
