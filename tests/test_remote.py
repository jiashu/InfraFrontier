"""Exercise real worker-side execution over a local substitute for the SSH transport."""
import json
import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
import yaml
from tests import test_engineering
from pm.fleet import configure, place
from pm.engineering import baseline, load
from pm.actions import project
from runtimes.remote import execute_worker, install


class Remote(unittest.TestCase):
    cli = test_engineering.Managed.cli
    git = test_engineering.Managed.git

    def setUp(self):
        test_engineering.Managed.setUp(self)
        project = self.repo/".project"
        path = project/"project.yaml"
        data = yaml.safe_load(path.read_text())
        inventory = dict(slots=2,devices=["2","3"])
        configure(data,dict(nodes=dict(builder=inventory)))
        first = data["tasks"]["T01"]
        first.update(node="builder",needs=dict(agents=1,devices=1))
        other = dict(first,paths=["src/other.py"])
        place(data,first)
        place(data,other)
        data["tasks"]["T02"] = other
        data["baseline"].append("T02")
        path.write_text(yaml.safe_dump(data))
        config = dict(runtimes=dict(ssh=dict(enabled=True,hosts=dict(builder="test-host"))))
        (project/"runtimes.yaml").write_text(yaml.safe_dump(config))
        self.remote = self.tmp/"remote"
        settings = self.remote/".config/infrafrontier"
        settings.mkdir(parents=True)
        program = """import os,json,pathlib
task=json.loads(os.environ['INFRAFRONTIER_TASK'])
assert not pathlib.Path('.project').exists()
assert 'HOME' in os.environ and 'IF_USER_SECRET' not in os.environ
assert len(os.environ['INFRAFRONTIER_LEASE'])==20
path = pathlib.Path(task['paths'][0])
path.parent.mkdir(exist_ok=True)
path.write_text('device = '+os.environ['CUDA_VISIBLE_DEVICES'])
"""
        self.config = dict(inventory,node="builder",command=[sys.executable,"-c",program])
        (settings/"worker.yaml").write_text(yaml.safe_dump(self.config))
        ssh = self.tmp/"ssh"
        ssh.write_text(f"""#!{sys.executable}
import sys,os
extra = sys.argv[-1:] if sys.argv[-1]=='inventory' else []
assert sys.argv[-3-len(extra):][:3]==['test-host','infrafrontier','remote-worker']
assert '-oStrictHostKeyChecking=yes' in sys.argv
os.environ['HOME']={str(self.remote)!r}
os.execv(sys.executable,[sys.executable,{str(test_engineering.BASE/'infrafrontier')!r},'remote-worker']+extra)
""")
        ssh.chmod(0o700)
        env = patch.dict(os.environ, PATH=str(self.tmp)+os.pathsep+os.environ["PATH"],IF_USER_SECRET="private")
        env.start()
        self.addCleanup(env.stop)

    def test_inventory(self):
        gpu = self.tmp/"nvidia-smi"
        gpu.write_text("#!/bin/sh\necho '2, GPU-abcd'\necho '3, GPU-1234'\n")
        gpu.chmod(0o700)
        report = self.cli("runtime","gpu-inventory","builder")
        self.assertEqual(report["devices"],["2","3"])
        self.assertEqual(self.cli("status")["tasks"]["T01"]["status"],"Ready")
        settings = self.remote/".config/infrafrontier/worker.yaml"
        settings.write_text(yaml.safe_dump(dict(self.config,slots=1)))
        self.assertIn("differs",self.cli("runtime","gpu-inventory","builder",fail=True))

    def test_baseline(self):
        data = load(test_engineering.EX/"baseline.yaml")
        data["nodes"] = dict(builder=dict(slots=2,devices=["4","5"]))
        data["tasks"]["T01"].update(node="builder",needs=dict(agents=1,devices=2))
        state = project("GPU")
        baseline(self.repo,state,data)
        self.assertEqual(state["capacity"]["devices"],2)
        self.assertEqual(state["tasks"]["T01"]["needs"]["remote.builder.devices"],2)
        data["nodes"]["builder"]["devices"]=["0","0"]
        with self.assertRaises(ValueError):
            baseline(self.repo,project("Duplicate"),data)

    def test_stale_reply(self):
        ssh = self.tmp/"ssh"
        ssh.write_text(f"""#!{sys.executable}
import json,sys
request=json.load(sys.stdin)
request["lease"]["id"]="expired"
print(json.dumps(dict(version=1,lease=request["lease"],changes={{"src/copy.py":["QQ==",False]}})))
""")
        self.cli("--runtime","ssh","run","T01","one",fail=True)
        row = self.cli("status")["tasks"]["T01"]
        self.assertEqual(row["state"],"Running")
        self.assertFalse((Path(row["lease"]["path"])/"src/copy.py").exists())

    def test_remote_batch(self):
        self.assertEqual(self.cli("next","local")["batch"],[])
        result = self.cli("--runtime","ssh","run-ready")
        self.assertEqual(set(result),{"T01","T02"})
        for key in result:
            task = self.cli("status")["tasks"][key]
            self.assertEqual(task["state"],"Verification")
            lease = task["lease"]
            self.assertEqual((Path(lease["path"])/task["paths"][0]).read_text(),"device = "+lease["devices"][0])
            self.assertTrue((self.remote/".local/state/infrafrontier"/lease["id"]).is_file())

    def test_placement(self):
        self.cli("dispatch","T01","one",fail=True)
        a = self.cli("dispatch","T01","one","builder")["result"]
        b = self.cli("dispatch","T02","two","builder")["result"]
        self.assertNotEqual(a["slot"],b["slot"])
        self.assertEqual(a["devices"]+b["devices"],["2","3"])
        self.cli("capacity","remote.builder","5",actor="owner",fail=True)
        self.assertEqual(self.cli("runtime","diagnose","T01")["placement"]["devices"],a["devices"])

    def test_replay_and_expiry(self):
        lease = self.cli("dispatch","T01","one","builder")["result"]
        request = dict(lease=lease,version=1,files={},assignment=dict(paths=["src/copy.py"]))
        state = self.tmp/"locks"
        execute_worker(request,self.config,state)
        with self.assertRaises(FileExistsError):
            execute_worker(request,self.config,state)
        lease["expires"] = "2000-01-01T00:00:00+00:00"
        with self.assertRaisesRegex(ValueError,"Expired"):
            execute_worker(request,self.config,state)

    def test_path_escape(self):
        root = self.repo.resolve()
        for name in ("../bad",".git/config",".project/state","tests/outside"):
            with self.assertRaises(ValueError):
                install(root,{"src/ok":["QQ==",False],name:["Qg==",False]},["src"])
            self.assertFalse((root/"src/ok").exists())
