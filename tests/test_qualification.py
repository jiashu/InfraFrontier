from pathlib import Path
import json
import subprocess
import sys
import tempfile
import unittest
from examples.reference.demo import demo
from pm.engineering import load
from pm.qualification import pilot,matched
from tests import test_engineering


class Qualification(unittest.TestCase):
    cli = test_engineering.Managed.cli

    def test_rehearsal_blocks(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.tmp = Path(tmp)/"ref"
            demo(self.tmp)
            self.repo = self.tmp/"project"
            folder=self.tmp/"backup"
            archive=self.cli("backup",folder,actor="owner")
            def check():
                proc = subprocess.run([sys.executable,str(test_engineering.BASE/"infrafrontier"),
                    "--root",str(self.repo),"qualify",str(folder),archive["manifest_sha256"]],
                    capture_output=True,text=True)
                self.assertEqual(proc.returncode,2,proc.stderr)
                return json.loads(proc.stdout)
            result=check()
            self.assertTrue(result["checks"]["recovery"])
            self.assertFalse(result["ready_for_review"])
            self.assertEqual(set(result["missing"]),{"hardware","benchmark","pilot_targets",
                               "independent_workflows","staging_receipt","live_comparison","upstream_build"})
            self.cli("rotate","ci",self.tmp/"new-key",actor="owner")
            self.assertIn("recovery",check()["missing"])

    def test_scripted_measurements(self):
        summary = load(test_engineering.BASE/"evaluations/matched-summary.json")
        self.assertFalse(matched(summary))
        stub = dict(scripted=False,matched_pair=True,models=dict(native="fixture",dsh="fixture"),
                    cohorts={key:dict(attempts=2,accepted=1,trials_with_usage=2) for key in ("native","dsh")})
        self.assertTrue(matched(stub))
        stub["cohorts"]["dsh"]["attempts"]+=1
        self.assertFalse(matched(stub))

    def test_pilot(self):
        data=load(test_engineering.BASE/"evaluations/simulated.yaml")
        counts=dict(attempts=12,outcomes=dict(accepted=12))
        with self.assertRaises(ValueError):
            pilot(data,"abc",counts)
        data.update(candidate="simulated",revision="abc",measured=True)
        for row in data["cohorts"].values():
            row.update(hardware="fixture",attempts=row["accepted"])
        self.assertTrue(pilot(data,"abc",counts)["meets_pilot_targets"])
        counts["attempts"]=13
        with self.assertRaisesRegex(ValueError,"counts"):
            pilot(data,"abc",counts)
