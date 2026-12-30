from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from evaluations.pilot import require_pair
from runtimes.remote import inventory


class Adoption(unittest.TestCase):
    def test_generic_checkout(self):
        from examples.generic.demo import demo
        with tempfile.TemporaryDirectory() as tmp:
            result=demo(Path(tmp)/"generic project")
            self.assertTrue(result["evidence"]["integration"])
            self.assertEqual(result["project"]["name"],"Record processing")
            self.assertFalse(result["evidence_complete"])
            self.assertEqual(result["stages"],{})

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
