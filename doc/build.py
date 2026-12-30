"""Build offline user documents from parallel Markdown files and check local links."""
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import json
import re
import sys
import subprocess
from urllib.parse import urlsplit
import mistune
import yaml

ROOT = Path(__file__).resolve().parent
VERSION = (ROOT.parent/"VERSION").read_text().strip()
LANGS = ("en", "zh-CN")
NAMES = ("introduction", "quick-start", "architecture", "user-manual", "managed-workflow",
         "tutorials", "cli", "configuration", "operations", "qualification", "development", "artifacts", "reviews", "console", "requirements", "architecture-review", "design", "traceability", "verification", "lifecycle", "independence", "onboarding", "scenarios", "isolation", "troubleshooting")
render = mistune.create_markdown(plugins=["table"])


def sections(lang, name):
    path = ROOT / "source" / lang / (name + ".md")
    title, *parts = re.split(r"(?m)^## ", path.read_text())
    return title.strip().removeprefix("# "), [p.split("\n", 1) for p in parts]


def slug(label):
    return re.sub("[^a-z0-9]+", "-", label.lower()).strip("-")


def guide_links(body, lang):
    """Map GitHub Markdown links to offline pages with stable English IDs."""
    def offline(match):
        name, fragment = match.groups()
        if name not in NAMES:
            sys.exit(f"Unknown guide {name}")
        if fragment and lang != "en":
            translated = sections(lang, name)[1]
            english = sections("en", name)[1]
            anchors = {"#" + h: "#" + slug(e) for (h, _), (e, _) in zip(translated, english)}
            fragment = anchors[fragment]
        return f"]({name}.html{fragment or ''})"

    return re.sub(r"\]\(([a-z-]+)\.md(#[^)]+)?\)", offline, body)


def page(lang, name):
    zh = lang == "zh-CN"
    other = "en" if zh else "zh-CN"
    language = "English" if zh else "简体中文"
    design = "设计" if zh else "Design"
    title, parts = sections(lang, name)
    en = sections("en", name)[1]
    if len(en) != len(parts):
        sys.exit(f"Section mismatch in {name}")
    menu = ['<a class="brand" href="../../index.html">InfraFrontier</a>']
    menu.append(f'<a href="../../index.html#search">{"搜索" if zh else "Search"}</a>')
    for item in NAMES:
        current = ' aria-current="page"' if item == name else ""
        menu.append(f'<a href="{item}.html"{current}>{escape(sections(lang,item)[0])}</a>')
    menu.append(f'<a href="../../design/InfraFrontier.html?lang={lang}">{design}</a>')
    menu.append(f'<a class="language" hreflang="{other}" href="../{other}/{name}.html">{language}</a>')
    links, blocks = [], []
    for (label, body), (english, reference) in zip(parts, en):
        if re.findall(r"```.*?```",body,re.S) != re.findall(r"```.*?```",reference,re.S):
            sys.exit(f"Command mismatch in {name} / {label}")
        if lang == "en":
            for kind, example in re.findall(r"```(sh|yaml)\n(.*?)```", body, re.S):
                if kind == "yaml":
                    yaml.safe_load(example)
                else:
                    subprocess.run(["sh", "-n"], input=example, text=True, check=True)
        anchor = slug(english)
        links.append(f'<a href="#{anchor}">{escape(label)}</a>')
        content = render(guide_links(body, lang)).replace("design/InfraFrontier.html#",f"design/InfraFrontier.html?lang={lang}#").replace("<table>",'<div class="scroll"><table>').replace("</table>","</table></div>")
        blocks.append(f'<section id="{anchor}"><h2>{escape(label)}</h2>{content}</section>')
    number = NAMES.index(name)+1
    return f"""<!doctype html>
<html lang="{lang}"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · InfraFrontier</title><link rel="stylesheet" href="../reader.css"></head>
<body id="top"><nav>{''.join(menu)}</nav>
<div class="layout"><aside><strong>{'本页内容' if zh else 'On this page'}</strong>{''.join(links)}</aside>
<main><header><small>{'用户文档' if zh else 'USER DOCUMENTATION'} &nbsp; / &nbsp; v{VERSION} · {number:02} / {len(NAMES):02}</small>
<h1>{title}</h1></header>
{''.join(blocks)}
<footer><a href="#top">{'返回顶部' if zh else 'Back to top'}</a> · <a href="../../index.html">{'文档首页' if zh else 'Documentation home'}</a></footer></main></div>
<script>
const alt=document.querySelector(".language"),base=alt.getAttribute("href");
function sync(){{alt.href=base+location.hash}}
window.addEventListener("hashchange",sync);sync()
</script></body></html>
"""


def catalog():
    entries = []
    for name in NAMES:
        labels = [slug(h) for h, _ in sections("en", name)[1]]
        if len(labels) != len(set(labels)) or not all(labels):
            sys.exit(f"Invalid section IDs in {name}")
        for lang in LANGS:
            title, parts = sections(lang, name)
            for anchor, (heading, body) in zip(labels, parts):
                url = f"user/{lang}/{name}.html#{anchor}"
                plain = re.sub(r"\[([^]]+)\]\([^)]+\)", r"\1", body).replace("`", "")
                entries.append([lang, url, title + " · " + heading, " ".join(plain.split())])
    return json.dumps(entries, ensure_ascii=False).replace("<", r"\u003c")


def check_cli():
    help_text = subprocess.check_output([sys.executable, str(ROOT.parent / "infrafrontier"), "--help"], text=True)
    commands = set(max(re.findall(r"\{([a-z,-]+)\}", help_text), key=len).split(","))
    signatures = []
    for lang in LANGS:
        source = (ROOT / "source" / lang / "cli.md").read_text()
        rows = re.findall(r"(?m)^\| `([^`]+)` \|", source)
        documented = {row.split()[0] for row in rows if row[0].islower()}
        if commands != documented:
            sys.exit(f"CLI coverage mismatch in {lang}: {sorted(commands ^ documented)}")
        signatures.append(rows)
    if signatures[0] != signatures[1]:
        sys.exit("CLI reference translations have different signatures")
    return len(commands)


def index():
    rows = []
    for n,name in enumerate(NAMES,1):
        links = [f'<a lang="{lang}" href="user/{lang}/{name}.html">{sections(lang,name)[0]}</a>' for lang in LANGS]
        rows.append(f'<div class="entry"><small>{n:02}</small>{"".join(links)}</div>')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>InfraFrontier · Documentation / 文档中心</title><link rel="stylesheet" href="user/reader.css"></head>
<body><main class="home"><header><small>INFRAFRONTIER &nbsp; / &nbsp; v{VERSION} DOCUMENTATION</small>
<h1>InfraFrontier <span lang="zh-CN">文档中心</span></h1>
<p>Plan a project, run a task and review the evidence.<br><span lang="zh-CN">规划项目、执行任务并核对验收证据。</span></p></header>
<section><h2><label for="search">Search guides · 搜索指南</label></h2>
<input type="search" id="search" placeholder="e.g. deployment-result, 恢复演练">
<select id="filter" aria-label="Language / 语言"><option value="">Both · 双语</option>
<option value="en">English</option><option value="zh-CN">简体中文</option></select>
<noscript>Enable JavaScript for search · 搜索需要启用 JavaScript</noscript>
<p id="count" role="status"></p><ul id="matches"></ul></section>
<script id="catalog" type="application/json">{catalog()}</script><script src="user/search.js"></script>
<section><h2>User guides · 用户文档</h2>{''.join(rows)}</section>
<section><h2>Engineering · 工程设计</h2>
<p><a href="design/InfraFrontier.html">Historical design study 1.8 · 历史设计研究 1.8</a></p>
<p>Markdown for agents and maintainers · 面向智能体和维护者的 Markdown</p>
<p><a href="design/README.md">Design index</a> · <a href="design/architecture.md">Architecture</a> ·
<a href="design/execution.md">Execution</a> · <a href="design/verification.md">Verification</a> ·
<a href="design/implementation-status.md">Implementation status</a></p></section></main>
<script>if({json.dumps([slug(h) for h,_ in sections("en","introduction")[1]])}.includes(location.hash.slice(1)))location.replace("user/en/introduction.html"+location.hash)</script></body></html>
"""


def redirect(target, routes):
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>InfraFrontier</title>
<a href="{target}">Open document / 打开文档</a>
<script>const routes={json.dumps(routes,sort_keys=True)};
const key=location.hash.slice(1);
location.replace((Object.hasOwn(routes,key)?routes[key]:"{target}")+location.hash)</script></html>
"""


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids, self.links = set(), []

    def handle_starttag(self, tag, attrs):
        fields = dict(attrs)
        if "id" in fields:
            self.ids.add(fields["id"])
        if "src" in fields:
            self.links.append(fields["src"])
        if "href" in fields:
            self.links.append(fields["href"])


def main():
    count = check_cli()
    for file in (ROOT/"README.md", ROOT.parent/"README.md"):
        if "v"+VERSION not in file.read_text().split("##",1)[0]:
            sys.exit(f"Stale version in {file}")
    outputs = {"index.html":index()}
    routes = {}
    for name in NAMES:
        for lang in LANGS:
            outputs[f"user/{lang}/{name}.html"] = page(lang,name)
        for label,_ in sections("en",name)[1]:
            routes[slug(label)] = f"user/en/{name}.html"
    outputs["user-manual.html"] = redirect("user/en/user-manual.html",routes)
    outputs["InfraFrontier.html"] = redirect("design/InfraFrontier.html",{})
    outputs["implementation-status.html"] = redirect("design/implementation-status.md",{})
    pages = {}
    for name,content in outputs.items():
        path=ROOT/name
        if "--check" in sys.argv:
            if not path.exists() or content!=path.read_text():
                sys.exit("Rebuild "+name)
        else:
            path.write_text(content)
    for path in [*ROOT.rglob("*.html"), *ROOT.glob("design/*.md"), ROOT/"README.md", ROOT.parent/"README.md"]:
        pages[path]=Links()
        text=path.read_text()
        pages[path].feed(render(text) if path.suffix==".md" else text)
    for path,info in pages.items():
        for link in info.links:
            url=urlsplit(link)
            if url.scheme or url.netloc:
                continue
            dest=(path.parent/url.path).resolve() if url.path else path
            if not dest.is_file() or (url.fragment and dest in pages and url.fragment not in pages[dest].ids):
                sys.exit(f"{path.name} has a broken link to {link}")
    print(f"Verified {len(NAMES)*len(LANGS)} pages, {count} CLI commands, bilingual examples and local links.")


if __name__=="__main__":
    main()
