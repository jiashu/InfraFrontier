"""Owner-approved replay and bounded local repair, using disposable Git projects."""
import sys
from pathlib import Path
import unittest
from tests import test_engineering, test_runtimes


class Continuity(unittest.TestCase):
    cli = test_engineering.Managed.cli
    git = test_engineering.Managed.git
    setUp = test_engineering.Managed.setUp
    start = test_engineering.Managed.start

    def draft(self):
        directory,lease = self.start()
        (directory/"src").mkdir()
        file = directory/"src/copy.py"
        file.write_text("partial = 'λ'\n")
        self.cli("checkpoint","T01",lease,"paused at empty case")
        self.cli("handoff","T01",lease,"use draft",actor="owner",fail=True)
        self.cli("recover","T01","stopped and inspected",actor="owner")
        return file,lease

    def test_snapshot(self):
        directory,lease = self.start()
        (directory/"src").mkdir()
        file = directory/"src/copy.py"
        file.write_bytes(b"saved\\0contents")
        saved = self.cli("checkpoint","T01",lease,"known state","snapshot")["result"]["snapshot"]
        self.assertFalse(self.git("diff","--cached","--name-only",root=directory))
        file.write_bytes(b"broken")
        self.cli("recover","T01","stopped",actor="owner")
        self.cli("handoff","T01",lease,"use snapshot","wrong",actor="owner",fail=True)
        self.cli("handoff","T01",lease,"use snapshot",saved["sha256"],actor="owner")
        other,_ = self.start()
        self.assertEqual((other/"src/copy.py").read_bytes(),b"saved\\0contents")
        self.assertEqual(file.read_bytes(),b"broken")

    def test_resume(self):
        file,lease = self.draft()
        self.cli("handoff","T01",lease,"use draft",fail=True)
        self.cli("handoff","T01","stale","use draft",actor="owner",fail=True)
        self.cli("handoff","T01",lease,"use draft",actor="owner")
        file.write_text("later edit")
        path,other = self.start()
        self.assertNotEqual(lease,other)
        self.assertEqual((path/"src/copy.py").read_text(),"partial = 'λ'\n")
        history = self.cli("runtime","history","T01")
        self.assertIsNone(history["pending"])
        self.assertEqual(history["attempts"],2)
        self.assertIn("handoff",[e["action"] for e in history["events"]])
        self.cli("finish","T01",lease,fail=True)
        self.cli("finish","T01",other,"commit-scoped")

    def test_scope_and_corruption(self):
        file,lease = self.draft()
        extra = file.parent/"other"
        extra.write_text("outside")
        self.cli("handoff","T01",lease,"carry",actor="owner",fail=True)
        extra.unlink()
        record = self.cli("handoff","T01",lease,"carry",actor="owner")["result"]
        (self.repo/".project/artifacts/handoffs"/record["sha256"]).write_bytes(b"changed")
        self.cli("dispatch","T01","other",fail=True)
        self.assertEqual(self.cli("status")["tasks"]["T01"]["attempt"],1)
        self.cli("discard-handoff","T01",lease,actor="owner")
        path,_ = self.start()
        self.assertFalse((path/"src/copy.py").exists())

    def test_requirement_change(self):
        _,lease = self.draft()
        self.cli("handoff","T01",lease,"carry",actor="owner")
        self.cli("change","propose","CR1",test_engineering.EX/"change.yaml")
        self.cli("change","approve","CR1","1",actor="owner")
        path,_ = self.start()
        self.assertFalse((path/"src/copy.py").exists())

    def test_candidate_repair(self):
        directory,lease = self.start()
        (directory/"src").mkdir()
        (directory/"src/copy.py").write_text("partial = True")
        self.cli("finish","T01",lease,"commit-scoped")
        self.cli("handoff","T01",lease,"repair empty case",actor="owner")
        path,other = self.start()
        self.assertTrue((path/"src/copy.py").exists())
        row = self.cli("status")["tasks"]["T01"]
        self.assertEqual(row["handoff"]["note"],"repair empty case")
        self.assertFalse(row["revision"])
        self.assertFalse(row["evidence"])
        self.assertNotEqual(other,lease)


class Repairs(unittest.TestCase):
    cli = test_runtimes.Runtimes.cli
    git = test_runtimes.Runtimes.git
    configure = test_runtimes.Runtimes.configure
    setUp = test_runtimes.Runtimes.setUp

    def enable(self,limit):
        self.server.code = "def copy(x): return x\n"
        self.server.replacement = test_runtimes.CODE
        check = 'import runpy; x=bytearray(b"a"); f=runpy.run_path("src/copy.py")["copy"]; y=f(x); x.clear(); assert y==b"a"'
        self.settings.update(checks=dict(local=[sys.executable,"-I","-B","-c",check]),
                             repair_checks=["local"],max_repairs=limit)
        self.configure()

    def test_repair(self):
        self.enable(1)
        self.cli("run","T01","worker")
        events = self.cli("runtime","inspect","T01")["attempts"][0]
        self.assertEqual([e["details"]["exit_code"] for e in events if e["event"]=="local_check"],[1,0])
        self.assertEqual(events[-2]["details"]["usage"]["repairs"],1)
        self.assertEqual(self.cli("status")["tasks"]["T01"]["status"],"Verification")

    def test_stop(self):
        self.enable(0)
        self.cli("run","T01","worker",fail=True)
        row = self.cli("status")["tasks"]["T01"]
        self.assertEqual(row["state"],"Running")
        self.assertFalse(row["revision"])
        self.assertEqual(row["attempt"],1)

    def test_invalid_config(self):
        self.enable(-1)
        self.cli("run","T01","worker",fail=True)
        self.assertEqual(self.cli("status")["tasks"]["T01"]["attempt"],0)


class Scheduler(unittest.TestCase):
    def test_refill_and_reprioritize(self):
        from threading import Event
        from unittest.mock import patch
        from pm import worker
        third = Event()
        views = iter([["first","slow"],["urgent"],[],[]])
        def status(*args):
            return dict(batch=next(views,[]),trace={})
        def execute(root,args,name,stop):
            task = args[0]
            if task=="slow":
                self.assertTrue(third.wait(3))
            if task=="urgent":
                third.set()
            return dict(revision=task)
        with patch.object(worker.registry,"config",return_value={}), \
             patch.object(worker.registry,"resolve",return_value=("native",{})), \
             patch.object(worker,"call",side_effect=status), patch.object(worker,"run",side_effect=execute):
            results = worker.run_ready(Path("."),"native")
        self.assertEqual(set(results),{"first","slow","urgent"})
