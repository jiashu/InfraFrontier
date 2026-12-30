from pathlib import Path
import json
import shutil
import tempfile
import unittest
import yaml
from pm.onboard import command,preview,onboard,git,HOME,digest
from qualification.scenarios import parse,run,command as scenario,SUITES


class Scenarios(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root=Path(temp.name).resolve()
        shutil.copytree(HOME/"examples/scenarios",self.root,dirs_exist_ok=True)
        self.out=self.root/"out"

    def test_simulations(self):
        self.assertEqual(set(SUITES),{p.stem for p in self.root.glob("*.yaml")})
        for name in SUITES:
            folder=self.root/name
            state=run(folder,self.root/(name+".yaml"))
            self.assertEqual(state["status"],"passed",name)
            self.assertEqual(state,run(folder))
            self.assertEqual(json.loads((folder/"report.json").read_text()),state)
            self.assertTrue(scenario(["compare",folder,folder],None)["same_inputs"])

    def test_invalid(self):
        path=self.root/"feature.yaml"
        raw=path.read_text()
        for bad in [raw+"argv: [echo]\n",raw.replace("plans/","../"),raw.replace("simulated","python")]:
            path.write_text(bad)
            with self.assertRaises(ValueError):
                parse(path)
        path.write_text(raw)
        (self.root/"plans/feature.yaml").write_text("suite: rejection")
        with self.assertRaises(ValueError):
            parse(path)

    def test_human(self):
        src=self.root/"example"
        src.mkdir()
        git(src,"init","-q")
        git(src,"-c","user.name=Test","-c","user.email=test@example.org","commit","--allow-empty","-qm","test")
        file=self.root/"project.yaml"
        config=command(self.root,["init-config",src,file])
        config["engineering"]={"baseline":"baseline.yaml"}
        shutil.copy(HOME/"examples/generic/baseline.yaml",self.root/"baseline.yaml")
        file.write_text(yaml.safe_dump(config))
        onboard(file,preview(file)["fingerprint"])
        plan=self.root/"checks.yaml"
        plan.write_text("version: 1\nchecks: {Filter: [filtering]}")
        desc=dict(version=1,scenario=dict(id="review",name="Review",workflow="feature"),
                  inputs=dict(project=file.name,baseline="baseline.yaml"),review=dict(mode="human"),
                  verification=dict(plans=[dict(id="unit",file=plan.name,sha256=digest(plan.read_bytes()))]))
        manifest=self.root/"review.yaml"
        manifest.write_text(yaml.safe_dump(desc))
        first=run(self.out,manifest)
        self.assertEqual(first["status"],"blocked")
        self.assertIn("release_signoff",first["missing"])
        self.assertEqual(run(self.out)["run"],first["run"])
        self.assertTrue((self.out/"report.html").is_file())
        manifest.write_text(manifest.read_text()+"\n")
        with self.assertRaises(ValueError):
            run(self.out)
