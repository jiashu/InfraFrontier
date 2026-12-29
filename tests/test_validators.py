"""Domain contracts must hold during collection and attestation."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from pm.checks import collect
from pm.engineering import artifacts, head
from pm.validators import validate


class Validators(unittest.TestCase):
    def test_numeric(self):
        spec = dict(kind="numeric",expected=[1,2],atol=.01)
        self.assertEqual(validate(spec,"cpu",dict(values=[1.001,2]))["elements"],2)
        for values in ([1,3],[True,2],[float("nan"),2],[1]):
            with self.assertRaises(ValueError):
                validate(spec,"cpu",dict(values=values))

    def test_ir(self):
        spec = dict(kind="ir",allowed_ops=["add","mul"],required_ops=["mul"])
        graph = dict(inputs=["x"],nodes=[dict(id="y",op="mul",inputs=["x","x"])],result="y")
        validate(spec,"cpu",graph)
        for change in (dict(op="add"),dict(inputs=["future"]),dict(id="x"),dict(op="store")):
            bad = dict(graph,nodes=[dict(graph["nodes"][0],**change)])
            with self.assertRaises(ValueError):
                validate(spec,"cpu",bad)

    def test_memory(self):
        spec = dict(kind="lifetime",buffers=1)
        events = [dict(op=op,buffer="x",reader="a") for op in ("allocate","acquire","release","free")]
        validate(spec,"cpu",dict(events=events))
        for bad in (events[:-1],events[:2]+events[-1:],events[1:],events[:2]+events):
            with self.assertRaises(ValueError):
                validate(spec,"cpu",dict(events=bad))

    def test_collective(self):
        spec = dict(kind="collective",ranks=2,epochs=2)
        events = [dict(rank=r,epoch=e) for e in range(2) for r in range(2)]
        validate(spec,"simulator",dict(events=events))
        for bad in (events[:-1],events[::-1],events[:2]*2):
            with self.assertRaises(ValueError):
                validate(spec,"simulator",dict(events=bad))

    def test_hardware(self):
        spec = dict(kind="hardware",device="fixture",driver="v1")
        validate(spec,"hardware",dict(device="fixture",driver="v1",passed=True))
        with self.assertRaises(ValueError):
            validate(spec,"hardware",dict(device="fixture",driver="v2",passed=True))

    def test_measured_benchmark(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            repo = root/"project"
            repo.mkdir()
            subprocess.run(["git","init","-q"],cwd=repo,check=True)
            subprocess.run(["git","-c","user.email=test@example.invalid","-c","user.name=Test",
                            "commit","--allow-empty","-qm","input"],cwd=repo,check=True)
            sha = head(repo)
            spec = dict(kind="benchmark",unit="ms",min_samples=3,maximum=5,workload="add")
            meta = dict(unit="ms",workload="add")
            rule = dict(revision=1,checks=dict(speed="benchmark"),validators=dict(speed=spec),
                        benchmark=dict(meta,samples=3,maximum=5))
            project = dict(requirements=dict(R=rule))
            task = dict(requirements=["R"])
            def run(values):
                code = "import json; print(json.dumps("+repr(dict(meta,measurements=values))+"))"
                check = dict(environment="benchmark",validator=spec,argv=[sys.executable,"-c",code])
                plan = dict(revision=sha,requirements=dict(R=1),checks=dict(speed=check))
                (root/"plan").write_text(json.dumps(plan))
                return collect(repo,root/"plan",root/"manifest")
            for values in ([1],[7,8,0],[-1,0,1]):
                with self.assertRaises(ValueError):
                    run(values)
                self.assertFalse((root/"manifest").exists())
            manifest = run([1,3,8])
            info = manifest["checks"]["speed"]
            self.assertEqual(info["observed"],3)
            artifacts(repo,project,task,sha,manifest)
            for overrides in (dict(observed=1),dict(run="another"),dict(validator=dict(spec,maximum=12))):
                with self.assertRaises(ValueError):
                    artifacts(repo,project,task,sha,dict(manifest,checks=dict(speed=dict(info,**overrides))))

    def test_documented_rules(self):
        import yaml
        examples = yaml.safe_load((Path(__file__).resolve().parents[1]/"examples/domain-checks.yaml").read_text())
        for name,case in examples.items():
            environment = name if name in ("benchmark","hardware") else "simulator"
            with self.subTest(name=name):
                validate(case["validator"], environment, case["output"])
