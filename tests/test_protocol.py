import unittest
from pm.engineering import load
from pm.protocol import replay


class Protocol(unittest.TestCase):
    def setUp(self):
        self.data=load("examples/reference/pull.yaml")
        self.e=self.data["events"]

    def test_valid_pull(self):
        self.assertEqual(replay(self.data)["ignored"],1)

    def test_missing_conditions(self):
        for n in (4,5,6,8,10,11,12,13,14):
            with self.subTest(event=n),self.assertRaises(ValueError):
                replay(dict(contract=3,events=self.e[:n]+self.e[n+1:]))

    def test_late_reader(self):
        self.e.insert(11,dict(event="read",id="v1",reader="late"))
        with self.assertRaisesRegex(ValueError,"late reader"):
            replay(self.data)

    def test_joint(self):
        self.e[2]["independent"]=False
        self.e[4:7]=[dict(event="joint",id="tx",epoch=2)]
        self.e.insert(6,dict(event="release",id="tx",epoch=2,source="v1"))
        replay(self.data)
        with self.assertRaisesRegex(ValueError,"unsupported early"):
            replay(dict(self.data,contract=2))

    def test_push(self):
        self.e[2]["mode"]="push"
        with self.assertRaisesRegex(ValueError,"invalid completion"):
            replay(self.data)
        self.e[7]["actor"]="source"
        replay(self.data)
