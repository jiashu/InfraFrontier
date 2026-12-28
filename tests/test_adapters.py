import json, subprocess, tempfile, unittest, sys
from pathlib import Path
from pm.adapters import issues, portfolio

class Adapters(unittest.TestCase):
    def test_issues(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"issues.json"
            path.write_text(json.dumps([dict(number=6,title="Fix",labels=[dict(name="P0")]),dict(number=9,state="CLOSED")]))
            result=issues(path,"M1")
            self.assertEqual(list(result),["GH-6"])
            self.assertEqual(result["GH-6"]["priority"],"P0")

    def test_claim(self):
        with tempfile.TemporaryDirectory() as d:
            roots=[Path(d)/x for x in ("a","b")]
            for r in roots:
                cmd=[sys.executable,"infrafrontier","--root",str(r)]
                subprocess.check_output(cmd+["init","--demo"])
            owners=["A","B"]
            processes=[subprocess.Popen(cmd+["claim",w],stdout=subprocess.PIPE,stderr=subprocess.PIPE) for w in owners]
            results=[proc.communicate() for proc in processes]
            self.assertEqual(sum(proc.returncode==0 for proc in processes),1,results)
            data=portfolio(roots,Path(d)/"portfolio.html")
            self.assertEqual(data[0]["next"],["T01"])
            self.assertEqual(data[1]["next"],[])
