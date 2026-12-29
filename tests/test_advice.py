import json
import tempfile
from pathlib import Path
import unittest
from pm.advice import import_plan,search
from pm.proposals import export_note
from pm.performance import select,runtime_signature


class Advice(unittest.TestCase):
    def test_imports(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp).resolve()
            (root/"pkg").mkdir()
            (root/"pkg/a.py").write_text("from . import b\nraise RuntimeError")
            (root/"pkg/b.py").touch()
            spec=dict(tasks={s:dict(paths=["pkg/"+s+".py"]) for s in "ab"})
            self.assertEqual(import_plan(root,spec)["tasks"]["a"]["deps"],["b"])
            self.assertNotIn("deps",spec["tasks"]["a"])
            (root/"pkg/b.py").write_text("import pkg.a")
            with self.assertRaisesRegex(ValueError,"cycle"):
                import_plan(root,spec)

    def test_search(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            rule=dict(revision=1,contract="copy")
            bundle=export_note(dict(requirements={"F":rule},guidance={"F":dict(note="Check aliasing",revision=1)}),"F")
            (root/"one.json").write_text(json.dumps(bundle))
            bundle["payload"]["note"]="unsafe aliasing"
            (root/"two.json").write_text(json.dumps(bundle))
            self.assertEqual([m["file"] for m in search(rule,root,"Aliasing")],["one.json"])
            self.assertFalse(search(dict(rule,contract="other"),root,"aliasing"))

    def test_cost(self):
        task=dict(component="runtime",risk="R1",autonomy="L2",requirements=["F"])
        project=dict(base="base",tasks={"T":task},requirements={"F":dict(revision=1)})
        def row(name,tokens):
            return dict(task="T",base="base",runtime=name,signature=runtime_signature({}),
                        inputs={"F":1},outcome="accepted",submitted=True,tokens=tokens)
        rows=[row("native",100),row("dsh",20)]
        def pick():
            return select(project,"T",["native","dsh"],dict(native={},dsh={}),rows,1,{"native":1,"dsh":2})[0]
        self.assertEqual(pick(),"dsh")
        del rows[0]["tokens"]
        self.assertEqual(pick(),"native")
