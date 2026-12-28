"""Build the offline reader pages. The bilingual design is maintained directly."""
from html import escape
from html.parser import HTMLParser
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit
import mistune

ROOT = Path(__file__).resolve().parent
PAGES = {
    "index.html": ("Introduction", ["introduction.md"], "Choose a workflow and explore the transfer example."),
    "InfraFrontier.html": ("Design", [], ""),
    "user-manual.html": ("User manual", ["user-manual.md", "managed-workflow.md"], "From the first task to a reviewed release."),
    "implementation-status.html": ("Implementation status", ["implementation-status.md"], "Local coverage, verification evidence and external dependencies."),
}
render = mistune.create_markdown(plugins=["table"])


def page(name):
    title, files, tagline = PAGES[name]
    menu = "".join(f'<a href="{path}"' + (' aria-current="page"' if path==name else '') +
                   f'>{label}</a>' for path,(label,_,_) in PAGES.items())
    sections,links=[],[]
    for file in files:
        source=(ROOT/file).read_text()
        if file=="managed-workflow.md":
            source=source.replace("# InfraFrontier managed engineering workflow","## Managed engineering",1)
        for section in re.split(r"(?m)^## ",source)[1:]:
            label,body=section.split("\n",1)
            anchor=re.sub("[^a-z0-9]+","-",label.lower()).strip("-")
            links.append(f'<a href="#{anchor}">{escape(label)}</a>')
            content=render(body).replace("<table>",'<div class="scroll"><table>').replace("</table>","</table></div>")
            sections.append(f'<section id="{anchor}"><h2>{escape(label)}</h2>{content}</section>')
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{title} · InfraFrontier</title><link rel="stylesheet" href="reader.css"></head>
<body><nav aria-label="Document set"><b>InfraFrontier</b>{menu}</nav>
<div class="layout"><aside><strong>On this page</strong>{''.join(links)}</aside>
<main><header><small>INFRAFRONTIER &nbsp; / &nbsp; DOCUMENTATION</small>
<h1>{title}</h1><p>{tagline}</p></header>
{''.join(sections)}
<footer><a href="#top">Back to top</a> · <a href="index.html">Documentation home</a></footer></main></div></body></html>
"""


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids={"top"}
        self.links=[]
    def handle_starttag(self,tag,attrs):
        fields=dict(attrs)
        if "id" in fields:
            self.ids.add(fields["id"])
        if "href" in fields:
            self.links.append(fields["href"])


def main():
    for name,(_,sources,_) in PAGES.items():
        if not sources:
            continue
        path=ROOT/name
        content=page(name)
        if "--check" in sys.argv:
            if not path.exists() or content!=path.read_text():
                sys.exit("Rebuild "+name)
        else:
            path.write_text(content)
    pages={}
    for name in PAGES:
        path=ROOT/name
        pages[path]=Links()
        pages[path].feed(path.read_text())
    for path,info in pages.items():
        for link in info.links:
            url=urlsplit(link)
            if url.scheme or url.netloc:
                continue
            dest=(ROOT/url.path).resolve() if url.path else path
            if not dest.is_file() or (url.fragment and dest in pages and url.fragment not in pages[dest].ids):
                sys.exit(f"{path.name} has a broken link to {link}")
    print("Checked all four documents and local links.")


if __name__=="__main__":
    main()
