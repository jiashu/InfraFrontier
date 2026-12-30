import unittest
import yaml
from tests import test_registry, test_engineering
from pm.engineering import load


class Specs(unittest.TestCase):
    cli=test_registry.Registry.cli
    git=test_registry.Registry.git

    def setUp(self):
        test_registry.Registry.setUp(self)
        self.docs=self.tmp/"docbranch"
        self.git("worktree","add","-b","documents",str(self.docs))
        self.cli("enroll","auditor","requirements-reviewer",self.tmp/"auditor",actor="owner")
        self.spec=load(test_engineering.EX/"baseline.yaml")["requirements"]["FR-01"]

    def add(self,key,kind,meta,rev=1,deps=(),reviewer="auditor",approve=True):
        source="docs/"+key+".md"
        (self.docs/source).write_text(f"# {key} {rev}\n")
        self.git("add",source,root=self.docs)
        self.git("commit","-qm","draft",root=self.docs)
        desc=self.tmp/"descriptor.yaml"
        desc.write_text(yaml.safe_dump(dict(id=key,title=key,revision=rev,owner="runtime-lead",
            source=source,type=kind,source_ref="refs/heads/documents",metadata=meta,
            dependencies=[dict(id=k,revision=r) for k,r in deps])))
        op=["register"] if rev==1 else ["revise",key]
        self.cli("artifact",*op,desc,actor="owner")
        review=self.cli("artifact","submit",key,rev,reviewer,actor="owner")["result"]
        if approve:
            self.cli("reviews","approve",review["id"],rev,actor=reviewer)
        return review["id"]

    def test_tree(self):
        self.cli("requirements","validate",fail=True)
        self.add("BR-1","business-requirement",dict(requirement=self.spec))
        self.add("FR-01","functional-requirement",dict(requirement=self.spec),deps=[("BR-1",1)])
        self.assertEqual(self.cli("requirements","tree")["result"]["FR-01"],["BR-1"])
        self.assertEqual(self.cli("requirements","impact","BR-1")["result"]["tasks"],["T01"])
        out=self.tmp/"srs.md"
        self.cli("requirements","export-srs",out)
        self.assertIn(self.spec["acceptance"],out.read_text())
        change=test_engineering.EX/"change.yaml"
        self.cli("change","propose","C1",change)
        cmd=("change","approve","C1","1")
        self.cli(*cmd,actor="owner",fail=True)
        rid=self.add("FR-01","functional-requirement",dict(requirement=load(change)["proposed"]),
                     rev=2,deps=[("BR-1",1)],approve=False)
        self.cli(*cmd,actor="owner",fail=True)
        self.cli("reviews","approve",rid,"2",actor="auditor")
        self.cli(*cmd,actor="owner")
        self.assertFalse(self.cli("requirements","validate")["result"]["gaps"])
        self.cli("artifact","validate")
