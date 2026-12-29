"""Real coordinator + disposable worktrees, scripted model responses only."""
import importlib.util
import json
import os
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from evaluations.fixture import Endpoint
from pathlib import Path
from unittest.mock import patch

import yaml
from tests import test_engineering
from runtimes.base import TaskContext
from runtimes.native import tool

CODE = "def copy(x):\n    return bytes(x)\n"


class Runtimes(unittest.TestCase):
    cli = test_engineering.Managed.cli
    git = test_engineering.Managed.git

    def setUp(self):
        test_engineering.Managed.setUp(self)
        server = self.server = ThreadingHTTPServer(("127.0.0.1",0),Endpoint)
        server.target = "src/copy.py"
        server.code = CODE
        threading.Thread(target=server.serve_forever,daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        self.settings = dict(enabled=True,model="deepseek-v4-flash",credential_env="IF_TEST_TOKEN",
                             base_url=f"http://127.0.0.1:{server.server_port}")
        env = patch.dict(os.environ, IF_TEST_TOKEN="test-private-value")
        env.start()
        self.addCleanup(env.stop)
        self.configure()

    def configure(self, **execution):
        cfg = dict(default_runtime="native",execution=execution,
                   runtimes=dict(native=self.settings,dsh=self.settings,codex=dict(enabled=True)))
        (self.repo/".project/runtimes.yaml").write_text(yaml.safe_dump(cfg))

    def exercise(self, runtime):
        self.cli("runtime","doctor",runtime)
        result = self.cli("--runtime",runtime,"run","T01","worker")
        task = self.cli("status")["tasks"]["T01"]
        self.assertEqual(task["status"],"Verification")
        path = Path(task["lease"]["path"])
        self.assertEqual((path/"src/copy.py").read_text(),CODE)
        events = self.cli("runtime","inspect","T01")["attempts"][0]
        self.assertEqual(events[-1]["event"],"handoff")
        self.assertNotIn("test-private-value",json.dumps(events))
        plan = self.tmp/"plan.json"
        manifest = self.tmp/"manifest.json"
        check = 'import runpy;f=runpy.run_path("src/copy.py")["copy"];x=bytearray(b"a");y=f(x);x.clear();assert y==b"a"'
        plan.write_text(json.dumps(dict(revision=result["revision"], requirements={"FR-01":1},
            checks={"contract":dict(environment="simulator",argv=[sys.executable,"-c",check])})))
        self.cli("collect",path,plan,manifest)
        self.cli("attest","T01",manifest,actor="ci")
        self.cli("review","T01",result["revision"],actor="review")

    def test_native(self):
        self.exercise("native")

    @unittest.skipUnless(importlib.util.find_spec("deepseek_harness"),"install requirements-dsh.txt")
    def test_dsh(self):
        self.exercise("dsh")

    def test_codex_cli_contract(self):
        binary = self.tmp/"codex"
        binary.write_text(f"""#!{sys.executable}
import sys,json,pathlib
if 'login' in sys.argv: sys.exit(0)
assert 'workspace-write' in sys.argv and 'never' in sys.argv
assert 'T01' in sys.stdin.read()
pathlib.Path('src').mkdir()
pathlib.Path('src/copy.py').write_text({CODE!r})
print(json.dumps(dict(type='thread.started',thread_id='trial')))
print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=9))))
""")
        binary.chmod(0o700)
        with patch.dict(os.environ, PATH=str(self.tmp)+os.pathsep+os.environ["PATH"]):
            self.exercise("codex")

    def test_preflight(self):
        del os.environ["IF_TEST_TOKEN"]
        self.cli("run","T01","worker",fail=True)
        self.cli("--runtime","native","run","T01","worker","--","true",fail=True)
        self.assertEqual(self.cli("status")["tasks"]["T01"]["status"],"Ready")

    def test_scope(self):
        self.server.target = "tests/bypass.py"
        self.cli("run","T01","worker",fail=True)
        task = self.cli("status")["tasks"]["T01"]
        self.assertEqual(task["state"],"Running")
        path = Path(task["lease"]["path"])
        self.assertFalse((path/"tests/bypass.py").exists())
        (path/"outside").write_text("x")
        self.cli("finish","T01",task["lease"]["id"],"commit-scoped",fail=True)
        self.assertEqual(self.git("rev-parse","HEAD",root=path),task["lease"]["input_commit"])

    def test_budget(self):
        self.configure(max_model_calls=1)
        self.assertIn("budget exhausted",self.cli("run","T01","worker",fail=True))
        self.assertEqual(self.cli("status")["tasks"]["T01"]["state"],"Running")

    def test_batch(self):
        self.assertEqual(list(self.cli("run-ready")),["T01"])
        self.assertEqual(self.cli("run-ready"),{})

    def test_symlink(self):
        ctx = TaskContext("test",dict(lease=dict(path=str(self.repo)),paths=["src"]),{})
        (self.repo/"src").symlink_to(self.tmp)
        with self.assertRaises(ValueError):
            tool(ctx,{},"apply_patch",dict(path="src/x",old="",new="no"))

    def test_worker_crash(self):
        self.cli("run","T01","worker","--",sys.executable,"-c","raise SystemExit(17)",fail=True)
        logs = self.cli("runtime","inspect","T01")["attempts"][0]
        self.assertEqual(logs[-2]["details"]["reason"],"worker exit 17")
        self.assertEqual(logs[-1]["event"],"stopped")
        report = self.cli("runtime","diagnose","T01")
        self.assertIn("owner recovery", report["action"])
        self.assertTrue(report["inputs_current"])
        self.assertFalse(report["dirty"])
        self.cli("recover","T01","confirmed stopped",actor="owner")

    def test_malformed_response(self):
        self.server.invalid = True
        self.assertIn("JSONDecodeError",self.cli("run","T01","worker",fail=True))
        self.assertEqual(self.cli("status")["tasks"]["T01"]["state"],"Running")

    def test_cancel(self):
        from runtimes.supervisor import execute
        from datetime import datetime, timezone, timedelta
        lease = dict(path=str(self.repo),id="cancel",input_commit="test",
                     expires=(datetime.now(timezone.utc)+timedelta(seconds=3)).isoformat())
        ctx = TaskContext("T01",dict(lease=lease),{})
        stop = threading.Event()
        stop.set()
        result = execute(self.repo,ctx,"subprocess",{},[sys.executable,"-c","import time;time.sleep(30)"],
                         self.tmp/"cancel.jsonl",stop)
        self.assertEqual(result.outcome,"interrupted")

    def test_parallel_l1(self):
        self.server.route_by_task = True
        path = self.repo/".project/project.yaml"
        project = yaml.safe_load(path.read_text())
        first = project["tasks"]["T01"]
        first["autonomy"] = "L1"
        project["tasks"]["T02"] = dict(first,paths=["src/other.py"],autonomy="L2")
        project["baseline"].append("T02")
        path.write_text(yaml.safe_dump(project))
        result = self.cli("run-ready")
        self.assertEqual(result["T01"]["status"],"owner handoff")
        self.assertEqual(result["T02"]["paths"],["src/other.py"])
        self.assertTrue(self.cli("runtime","diagnose","T01")["dirty"])
        self.assertTrue(self.git("status","--porcelain",root=result["T01"]["worktree"]))

    def test_zero_acceptance(self):
        from pm.scorecard import compare
        data = yaml.safe_load((test_engineering.BASE/"evaluations/simulated.yaml").read_text())
        data["cohorts"]["manual"].update(accepted=0,attempts=3)
        result = compare(data)
        self.assertEqual(result["manual"]["acceptance_rate"],0)
        self.assertIsNone(result["manual"]["per_change"]["tokens"])
        self.assertFalse(result["simulated"]["meets_pilot_targets"])
