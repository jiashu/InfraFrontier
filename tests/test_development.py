import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import dev


class Development(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ("VERSION", "README.md", "doc/README.md", "CHANGELOG.md",
                     "doc/design/releases.md", "doc/design/implementation-status.md",
                     *(f"doc/source/{lang}/{page}.md" for lang in ("en", "zh-CN")
                       for page in ("architecture", "introduction"))):
            dest = self.root / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(dev.ROOT / name, dest)

    def test_current(self):
        self.assertEqual(dev.release_metadata(self.root), "v" + (self.root / "VERSION").read_text().strip())

    def test_invalid_versions(self):
        for bad in ("", "5.0", "05.0.1", "5.0.1-dev"):
            with self.subTest(version=bad), self.assertRaises(ValueError):
                (self.root / "VERSION").write_text(bad)
                dev.release_metadata(self.root)

    def test_stale_or_missing_document(self):
        for file in self.root.rglob("*.md"):
            with self.subTest(file=file):
                original = file.read_text()
                file.write_text("# Stale v0.0.0\n")
                with self.assertRaises(ValueError):
                    dev.release_metadata(self.root)
                file.write_text(original)

    def test_duplicate_release(self):
        tag = dev.release_metadata(self.root)
        with (self.root / "CHANGELOG.md").open("a") as stream:
            stream.write(f"\n## {tag} Duplicate\n")
        with self.assertRaises(ValueError):
            dev.release_metadata(self.root)

    def test_bootstrap_preserves_existing_directory(self):
        folder = self.root / ".venv"
        folder.mkdir()
        with patch.object(dev, "ROOT", self.root), self.assertRaises(ValueError):
            dev.bootstrap()
        self.assertEqual(list(folder.iterdir()), [])
