"""Development and release checks for a local InfraFrontier checkout."""
import argparse
import importlib.metadata
import importlib.util
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import venv

ROOT = Path(__file__).resolve().parent


def run(*args):
    subprocess.run(args, cwd=ROOT, check=True)


def bootstrap():
    env = ROOT / ".venv"
    if env.is_symlink() or (env.exists() and not (env / "pyvenv.cfg").is_file()):
        raise ValueError("Use a dedicated .venv directory")
    if not env.exists():
        venv.create(env, with_pip=True)
    python = env / "bin/python"
    run(python, "-m", "pip", "install", "-r", "requirements-dev.txt")
    run(python, __file__, "doctor")


def doctor():
    if sys.version_info < (3, 10):
        raise ValueError("Python 3.10 or newer required")
    run("git", "--version")
    node = subprocess.check_output(["node", "--version"], text=True).strip()
    if int(node.removeprefix("v").split(".")[0]) < 18:
        raise ValueError("Node.js 18 or newer required")
    print("Python", sys.version.split()[0], "Node.js", node)
    for line in (ROOT / "requirements-dev.txt").read_text().splitlines():
        if "==" in line:
            package, expected = line.split("==")
            if importlib.metadata.version(package) != expected:
                raise ValueError(f"Expected {package}=={expected}. Run python3 dev.py bootstrap")
    run(sys.executable, "-m", "pip", "check")
    print("DSH SDK:", "installed" if importlib.util.find_spec("deepseek_harness") else "optional, absent")
    print("IF_BROWSER:", shutil.which(os.getenv("IF_BROWSER", "")) or "optional, unavailable")


def release_metadata(root):
    version = (root / "VERSION").read_text().strip()
    if not re.fullmatch(r"(?:0|[1-9]\d*)(?:\.(?:0|[1-9]\d*)){2}", version):
        raise ValueError("VERSION must contain major.minor.patch")
    tag = "v" + version
    for name in ("CHANGELOG.md", "doc/design/releases.md", "doc/design/implementation-status.md"):
        headers = re.findall(r"^## (\S+)", (root / name).read_text(), re.M)
        if not headers or headers[0] != tag or headers.count(tag) != 1:
            raise ValueError(f"Expected one leading release entry for {tag} in {name}")
    for name in ("README.md", "doc/README.md"):
        intro = (root / name).read_text().split("##", 1)[0]
        current = re.search(r"\bv\d+\.\d+\.\d+\b", intro)
        if not current or current[0] != tag:
            raise ValueError(f"Stale release in {name}")
    for lang in ("en", "zh-CN"):
        folder = root / "doc/source" / lang
        if f"**InfraFrontier {version}**" not in (folder / "architecture.md").read_text():
            raise ValueError(f"Stale architecture guide in {lang}")
        headings = re.findall(r"^## (\S+)", (folder / "introduction.md").read_text(), re.M)
        if headings.count(tag) != 1 or headings[-1] != tag:
            raise ValueError(f"Missing or stale latest release in {lang}")
    return tag


def check():
    tag = release_metadata(ROOT)
    run(sys.executable, "doc/build.py", "--check")
    with tempfile.TemporaryDirectory() as temp:
        run(sys.executable, "doc/publish.py", Path(temp) / "site")
    print(tag, "documentation and Pages preview verified")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["bootstrap", "doctor", "check", "test", "browser"])
    command = parser.parse_args().command
    if command == "bootstrap":
        bootstrap()
    elif command == "doctor":
        doctor()
    elif command == "check":
        check()
    elif command == "test":
        doctor()
        check()
        run(sys.executable, "-m", "unittest", "discover", "-v")
    elif command == "browser":
        if not shutil.which(os.getenv("IF_BROWSER", "")):
            raise ValueError("Set IF_BROWSER to a Chrome executable")
        run(sys.executable, "-m", "unittest", "-v", "tests.test_console.Console.test_browser",
            "tests.test_dashboard.Dashboard.test_browser")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, importlib.metadata.PackageNotFoundError, subprocess.CalledProcessError) as exc:
        sys.exit(str(exc))
