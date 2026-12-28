import hashlib
from pathlib import Path
import tempfile
import unittest
from pm.engineering import artifacts, load
from pm.scorecard import compare


class Controls(unittest.TestCase):
    def test_missing_gates(self):
        d=load("evaluations/simulated.yaml")
        self.assertTrue(compare(d)["simulated"]["meets_pilot_targets"])
        d["cohorts"]["simulated"]["faults"]=[0,0]
        self.assertFalse(compare(d)["simulated"]["gates"])

    def test_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            path=root/"file"
            path.write_bytes(b"123")
            t={"requirements":["FR"]}
            rule=dict(revision=1,checks={"check":"hardware"})
            p={"requirements":{"FR":rule}}
            check=dict(run="run",artifact=str(path),sha256=hashlib.sha256(b"123").hexdigest(),environment="hardware",result="pass")
            manifest=dict(revision="sha",requirements={"FR":1},checks={"check":check})
            with self.assertRaisesRegex(ValueError,"device"):
                artifacts(root,p,t,"sha",manifest)
            check.update(device="test-device",driver="simulated")
            artifacts(root,p,t,"sha",manifest)
            rule.update(checks={"check":"benchmark"},benchmark=dict(workload="test",maximum=5,samples=10,unit="ms"))
            check.update(environment="benchmark",workload="test",samples=10,observed=6,unit="ms")
            with self.assertRaisesRegex(ValueError,"benchmark"):
                artifacts(root,p,t,"sha",manifest)
