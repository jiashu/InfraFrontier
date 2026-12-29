"""Stage a static GitHub Pages artifact without changing the offline guides."""
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import subprocess
import sys
from urllib.parse import quote, urlsplit

from build import Links, NAMES, LANGS, ROOT, catalog

REPO = ROOT.parent
REPORTS = REPO / "examples/transfer/reports"


def pages():
    yield from ROOT.glob("*.html")
    yield ROOT / "design/InfraFrontier.html"
    for lang in LANGS:
        for name in NAMES:
            yield ROOT / "user" / lang / (name + ".html")
    yield from REPORTS.glob("*.html")


def validate(site):
    documents = {}
    for path in site.rglob("*.html"):
        parser = Links()
        parser.feed(path.read_text())
        documents[path] = parser
    documents[site / "index.html"].links.extend(row[1] for row in json.loads(catalog()))
    for path, parser in documents.items():
        for link in parser.links:
            url = urlsplit(link)
            if url.scheme or url.netloc:
                continue
            target = (path.parent / url.path).resolve() if url.path else path
            if url.path.startswith("/") or not target.is_relative_to(site) or not target.is_file():
                raise ValueError(f"Invalid site link in {path}: {link}")
            if url.fragment and target in documents and url.fragment not in documents[target].ids:
                # The sample dashboard renders its views from the hash at runtime.
                if target == site / "reports/index.html" and url.fragment in {"kanban", "dependencies"}:
                    continue
                raise ValueError(f"Missing section in {path}: {link}")


def publish(site):
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=REPO, text=True).strip()
    tracked = set(subprocess.check_output(["git", "ls-tree", "-r", "--name-only", revision],
                                          cwd=REPO, text=True).splitlines())
    repository = os.environ.get("GITHUB_REPOSITORY", "jiashu/InfraFrontier")
    blob = f"https://github.com/{repository}/blob/{revision}/"
    files = {p: p.relative_to(ROOT) if p.is_relative_to(ROOT) else Path("reports") / p.name
             for p in pages()}
    for name in ("user/reader.css", "user/search.js"):
        files[ROOT / name] = Path(name)
    site.mkdir(parents=True, exist_ok=False)
    for source, dest in files.items():
        if source.is_symlink() or source.relative_to(REPO).as_posix() not in tracked:
            raise ValueError(f"Unexpected publication input: {source}")
        output = site / dest
        output.parent.mkdir(parents=True, exist_ok=True)
        if source.suffix != ".html" or source.parent == REPORTS:
            shutil.copyfile(source, output)
            continue

        def rewrite(match):
            link = match[1]
            url = urlsplit(link)
            if url.scheme or url.netloc or not url.path:
                return match[0]
            target = (source.parent / url.path).resolve()
            if target in files:
                path = posixpath.relpath(files[target].as_posix(), dest.parent.as_posix())
            else:
                relative = target.relative_to(REPO).as_posix()
                if relative not in tracked:
                    raise ValueError(f"Untracked link target: {relative}")
                path = blob + quote(relative)
            return 'href="' + url._replace(path=path).geturl() + '"'

        html = re.sub(r'href="([^"]*)"', rewrite, source.read_text())
        if dest.name == "implementation-status.html":
            html = html.replace('"design/implementation-status.md"', '"' + blob + 'doc/design/implementation-status.md"')
        output.write_text(html)
    (site / "revision.txt").write_text(revision + "\n")
    validate(site)
    print(f"Validated {len(files)} published files and revision {revision}")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: python3 doc/publish.py NEW_OUTPUT_DIRECTORY")
    publish(Path(sys.argv[1]).resolve())
