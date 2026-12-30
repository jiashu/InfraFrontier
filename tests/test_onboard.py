import tempfile
from pathlib import Path
import unittest
import yaml
from pm.onboard import command,preview,onboard,status,git,HOME,load


class Onboard(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name).resolve()
        self.source=self.base/"sample"
        self.source.mkdir()
        git(self.source,"init","-q")
        (self.source/"AGENTS.md").write_text("local")
        self.commit()
        self.file=self.base/"project.yaml"
        self.data=command(self.base,["init-config",str(self.source),str(self.file)])
        self.dest=self.base/"managed/sample"

    def commit(self):
        git(self.source,"add",".")
        git(self.source,"-c","user.name=Test","-c","user.email=test@example.org","commit","-qm","test")

    def save(self):
        self.file.write_text(yaml.safe_dump(self.data))

    def test_layouts(self):
        for i,path in enumerate(["lib/a.py","src/main.cpp","packages/sub/docs/index.md","CMakeLists.txt",
                                 "docs/concepts/guide.md","README.md","harness/cli.py"]):
            src=self.source/path
            src.parent.mkdir(parents=True,exist_ok=True)
            src.write_text("clean")
            self.commit()
            src.write_text("dirty")
            self.data["workspace"]["destination"]="copy"+str(i)
            self.data["engineering"]={"baseline":str(HOME/"examples/generic/baseline.yaml")}
            self.save()
            plan=preview(self.file)
            dst=Path(plan["destination"])
            self.assertFalse(dst.exists())
            self.assertTrue(plan["source"]["dirty"])
            result=onboard(self.file,plan["fingerprint"])
            self.assertEqual(status(dst),result)
            self.assertTrue(load(dst/".project/project.yaml")["bound_evidence"])
            self.assertEqual(load(dst/".project/project.yaml")["project_id"],result["project_id"])
            self.assertEqual((dst/"AGENTS.md").read_text(),"local")
            self.assertEqual((dst/path).read_text(),"clean")
            self.assertEqual(src.read_text(),"dirty")
            self.assertFalse((self.source/".project").exists())
            self.assertEqual(load(dst/".project/project.yaml")["lifecycle"]["profile"]["name"],"feature")
            self.assertTrue(preview(self.file)["conflicts"])

    def test_reject(self):
        plan=preview(self.file)
        self.data["project"]["name"]="changed"
        self.save()
        with self.assertRaises(ValueError):
            onboard(self.file,plan["fingerprint"])
        self.data["execution"]={"token":"private"}
        self.save()
        with self.assertRaises(ValueError):
            preview(self.file)
        del self.data["execution"]
        self.data["workspace"]["destination"]="sample/nested"
        self.save()
        with self.assertRaises(ValueError):
            preview(self.file)
        self.assertFalse(self.dest.exists())

    def test_cleanup(self):
        (self.base/"bad").write_text("requirements: {x: 1}\ntasks: {y: 1}")
        self.data["engineering"]={"baseline":"bad"}
        self.save()
        with self.assertRaisesRegex(ValueError,"baseline"):
            onboard(self.file,preview(self.file)["fingerprint"])
        self.assertFalse(self.dest.exists())
        self.assertFalse(self.dest.with_suffix(".private").exists())

    def test_symlink(self):
        (self.source/"docs").symlink_to(self.base)
        self.commit()
        self.assertIn("docs",preview(self.file)["conflicts"])
