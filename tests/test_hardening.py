import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from evaluations.metrics import summarize
from runtimes.base import Adapter
from runtimes.registry import resolve


class Hardening(unittest.TestCase):
    def test_partial_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/"events"
            path.write_text('{"event":"started"}\n{"event":{"test":true}')
            self.assertEqual(Adapter.inspect(path),[dict(event="started")])
            path.write_text('bad\n')
            with self.assertRaises(json.JSONDecodeError):
                Adapter.inspect(path)

    def test_endpoints(self):
        with patch.dict("os.environ",KEY="secret"):
            for url in ("http://example.com","https://name@host","https://host/?key=value","https://host:bad"):
                with self.subTest(url=url), self.assertRaises(ValueError):
                    resolve(dict(runtimes=dict(native=dict(enabled=True, model="example",
                            credential_env="KEY",base_url=url))),"native")

    def test_matched(self):
        row = dict(runtime="native",task="A",repetition=0,accepted=True,input_commit="a",
                   usage=dict(tokens=100),elapsed_seconds=1)
        other = dict(row,runtime="dsh")
        fail = dict(row,accepted=False,stage="verification",repetition=1,elapsed_seconds=5)
        rows = [row,other,fail,dict(fail,runtime="dsh",usage={})]
        stats = summarize(rows,False,dict(native=10,dsh=5))["cohorts"]
        self.assertEqual(stats["native"]["estimated_usd_per_accepted"],0.002)
        self.assertEqual(stats["native"]["p95_seconds"],5)
        self.assertIsNone(stats["dsh"]["tokens"])
        self.assertIsNone(summarize(rows,True,dict(native=1))["cohorts"]["native"]["estimated_cost_usd"])
        for invalid in ([row,row], [row,dict(other,input_commit="b")], rows[:-1]):
            with self.assertRaises(ValueError):
                summarize(invalid,False)
