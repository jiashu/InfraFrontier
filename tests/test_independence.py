from pathlib import Path
import re
import unittest


class Independence(unittest.TestCase):
    def test_core_boundary(self):
        root=Path(__file__).resolve().parents[1]
        files=[root/"infrafrontier"]
        for name in ("pm","qualification","runtimes"):
            files.extend((root/name).rglob("*.py"))
        for path in files:
            self.assertNotRegex(path.read_text(),re.compile(
                r"\b(?:pypto|simpler)\b|(?:from|import)\s+(?:examples\.case_studies|evaluations\.(?:onboarding|rehearsal|lifecycle_setup|lifecycle_report))|/(?:Users|home)/[^/ ]+/",re.I),path.name)

    def test_active_workflow(self):
        from pm.lifecycle import profile,validate
        self.assertNotIn("architecture",validate(profile("bugfix")))
        self.assertIn("architecture",validate(profile("feature")))
