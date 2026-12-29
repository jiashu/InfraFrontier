"""Release proposals, scoped guidance reuse and observed acceptance rates."""
import json
import unittest
import yaml

from pm.actions import project
from pm.engineering import baseline,load
from pm.model import snapshot
from pm.proposals import decompose
from tests import test_engineering, test_coordination, test_runtimes


class Planning(unittest.TestCase):
    cli = test_engineering.Managed.cli
    git = test_engineering.Managed.git
    setUp = test_engineering.Managed.setUp

    def test_proposal(self):
        spec = load(test_engineering.EX/"baseline.yaml")
        parent = spec["tasks"]["T01"]
        parent.update(hours=5,paths=["src/input.py","src/output.py"])
        spec["tasks"]["T02"] = dict(parent,paths=["src/main.py"],deps=["T01"])
        file = self.tmp/"proposal.yaml"
        file.write_text(yaml.safe_dump(spec))
        before = self.cli("status")["version"]
        result = self.cli("decompose",file,"T01")
        self.assertEqual(before,self.cli("status")["version"])
        self.assertEqual(load(file),spec)
        state = project("Candidate")
        baseline(self.repo,state,result)
        self.assertEqual(snapshot(state)["batch"],["T01-01","T01-02"])
        self.assertEqual(state["tasks"]["T02"]["deps"],["T01-01","T01-02"])
        self.assertEqual([state["tasks"][k]["hours"] for k in ("T01-01","T01-02")],[3,2])
        self.assertEqual(result["requirements"],spec["requirements"])

    def test_invalid_split(self):
        spec = load(test_engineering.EX/"baseline.yaml")
        parent = spec["tasks"]["T01"]
        for paths in (["src"],["src","src/sub"],["../x","y"],["a","b","c"]):
            parent["paths"] = paths
            with self.assertRaises(ValueError):
                decompose(spec,"T01")
        parent.update(paths=["a","b"],deps=["T01"])
        with self.assertRaisesRegex(ValueError,"cycle"):
            decompose(spec,"T01")

    def test_transfer(self):
        target = test_engineering.Managed()
        target.setUp()
        self.addCleanup(target.doCleanups)
        text = self.tmp/"reviewed"
        text.write_text("Check aliasing λ")
        self.cli("guidance","FR-01","1",text,actor="owner")
        self.cli("guidance-export","FR-01",fail=True)
        bundle = self.cli("guidance-export","FR-01",actor="owner")
        self.assertEqual(set(bundle),{"payload","sha256"})
        self.assertNotIn(str(self.repo),json.dumps(bundle))
        path = self.tmp/"note.json"
        path.write_text(json.dumps(bundle))
        args = ("guidance-import","FR-01","1",path,bundle["sha256"])
        target.cli(*args,fail=True)
        result = target.cli(*args,actor="owner")
        info = result["guidance"]["FR-01"]
        self.assertEqual(info["note"],text.read_text())
        self.assertEqual(info["source"]["sha256"],bundle["sha256"])
        original = path.read_text()
        bundle["payload"]["note"] = "Different note"
        path.write_text(json.dumps(bundle))
        self.assertIn("digest",target.cli(*args,actor="owner",fail=True))
        path.write_text(original)
        target.cli("change","propose","CR",test_engineering.EX/"change.yaml")
        target.cli("change","approve","CR","1",actor="owner")
        self.assertIn("contract",target.cli("guidance-import","FR-01","2",path,bundle["sha256"],
                                             actor="owner",fail=True))
        self.assertFalse(target.cli("status")["guidance"])


class Performance(unittest.TestCase):
    cli = test_runtimes.Runtimes.cli
    git = test_runtimes.Runtimes.git
    configure = test_runtimes.Runtimes.configure
    setUp = test_runtimes.Runtimes.setUp
    exercise = test_runtimes.Runtimes.exercise
    codex = test_coordination.Coordination.codex
    another = test_coordination.Coordination.another

    def test_adaptive(self):
        self.another()
        self.codex("pathlib.Path('src/other.py').write_text('draft=1')")
        self.cli("--runtime","codex","run","T02","worker")
        pending = self.cli("performance")["overall"]
        self.assertEqual(pending["submitted"],1)
        self.assertIsNone(pending["acceptance_rate"])
        self.cli("task","reject","T02","missing copy semantics",actor="owner")
        self.exercise("native")
        report = self.cli("performance")
        self.assertEqual(report["overall"]["acceptance_rate"],0.5)
        self.assertEqual(report["overall"]["timed_attempts"],2)
        self.assertIsNone(report["overall"]["total_tokens"])
        self.assertEqual(report["runtimes"]["native"]["outcomes"],{"accepted":1})
        self.assertEqual(report["runtimes"]["codex"]["outcomes"],{"rejected":1})
        routes = {"T02":["codex","native"]}
        self.configure(routes=routes)
        self.assertEqual(self.cli("coordinate","plan")["routes"]["T02"],"codex")
        self.configure(routes=routes,minimum_outcomes=1)
        plan = self.cli("coordinate","plan")
        self.assertEqual(plan["selection"]["T02"]["reason"],"acceptance rate")
        self.assertEqual(plan["routes"]["T02"],"native")
        self.server.route_by_task = True
        self.assertEqual(self.cli("coordinate","run")["states"]["T02"],"Verification")
        self.settings["model"]="another-model"
        self.configure(routes=routes,minimum_outcomes=1)
        self.assertEqual(self.cli("coordinate","plan")["routes"]["T02"],"codex")

    def test_failure(self):
        self.server.invalid = True
        self.cli("--runtime","native","run","T01","worker",fail=True)
        self.assertEqual(self.cli("performance")["overall"]["outcomes"],{"stopped":1})
        self.cli("recover","T01","confirmed stopped",actor="owner")
        report = self.cli("performance")
        self.assertEqual(report["overall"]["outcomes"],{"recovered":1})
        self.assertEqual(report["overall"]["attempts"],1)
        self.assertNotIn("test-private-value",json.dumps(report))
        log = next((self.repo/".project/artifacts/runtimes").glob("*.jsonl"))
        log.write_text("bad json\n")
        self.assertIn("unknown",self.cli("performance")["runtimes"])
