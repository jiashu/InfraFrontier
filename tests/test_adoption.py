from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from evaluations.pypto_shapes import SOURCE, run_case
from evaluations.onboarding import HELPER, PATCH, SHAPES
from evaluations.pilot import require_pair
from runtimes.remote import inventory


class Adoption(unittest.TestCase):
    def test_full_checkout(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/"upstream"
            (source/SOURCE).parent.mkdir(parents=True)
            (source/SOURCE).write_text("def generate_aligned_shape(rng,dtype,limit): return limit,limit")
            (source/"python/pypto").mkdir(parents=True)
            (source/"python/pypto/__init__.py").touch()
            (source/"AGENTS.md").write_text("Upstream guidance")
            def git(*args):
                return subprocess.check_output(["git","-C",str(source),*args],text=True).strip()
            git("init","-q")
            git("add",".")
            git("-c","user.name=Fixture","-c","user.email=test@example.invalid","commit","-qm","Fixture")
            revision = git("rev-parse","HEAD")
            (source/"AGENTS.md").write_text("Local edits")
            (root/"case").mkdir()
            result = run_case(source,root/"case",source_path=SOURCE,input_file=SOURCE,edit=HELPER,
                              profile="compiler",title="Normalize shapes",contract="alignment@1",
                              acceptance="Preserve rows",cases=512,probe_code=SHAPES,patch=PATCH,full=True)
            self.assertTrue(result["closed"] and result["rollback_invalidated"])
            self.assertEqual(result["revision"],revision)
            self.assertEqual(result["failures_after"],0)
            self.assertEqual((root/"case/project/AGENTS.md").read_text(),"Upstream guidance")
            self.assertEqual((source/"AGENTS.md").read_text(),"Local edits")
            self.assertFalse((source/HELPER).exists())
            self.assertEqual(git("rev-parse","HEAD"),revision)

    def test_pair(self):
        options = dict(model="same",base_url="https://example.invalid")
        require_pair({"native":options,"dsh":options})
        for other in (dict(model="different"),dict(options,base_url="https://other.invalid")):
            with self.assertRaises(ValueError):
                require_pair({"native":options,"dsh":other})
        with self.assertRaises(ValueError):
            require_pair({"native":options})

    @patch("runtimes.remote.subprocess.run")
    def test_inventory(self,run):
        run.return_value = SimpleNamespace(returncode=0,stdout="0, GPU-abcd\n1, GPU-1234\n")
        config = dict(node="lab",slots=1,devices=["0","GPU-1234"])
        self.assertEqual(inventory(config)["devices"],config["devices"])
        for devices in ([],["0","GPU-abcd"],["2"]):
            with self.assertRaises(ValueError):
                inventory(dict(config,devices=devices))
        run.return_value.returncode=1
        with self.assertRaises(ValueError):
            inventory(config)
