"""Approved component models and architecture decisions."""
from graphlib import TopologicalSorter
from html import escape

from .engineering import identifier, head
from .model import require
from .registry import get, check_source
from .specifications import latest, KINDS


def text(value):
    require(isinstance(value,str) and value.strip(),"Nonempty description required")


def approved(root,project,row,visited=None):
    if visited is None:
        visited=set()
    if row["id"] in visited:
        return
    visited.add(row["id"])
    require(row["status"]=="approved","Approval required for "+row["id"])
    check_source(root,row)
    if row["type"] in KINDS and row["id"] in project["requirements"]:
        require(row["metadata"]["requirement"]==project["requirements"][row["id"]],
                "Execution revision mismatch")
    for dep in row["dependencies"]:
        child=get(project,dep["id"])
        require(child["revision"]==dep["revision"],"Stale dependency "+dep["id"])
        approved(root,project,child,visited)


def model(project,row):
    spec=row["metadata"]
    if row["type"]=="adr":
        for name in ("context","decision","consequences"):
            text(spec[name])
        require(isinstance(spec["alternatives"],list) and spec["alternatives"],"Compare alternatives")
        for option in spec["alternatives"]:
            text(option)
        return
    require(row["type"]=="architecture","Select an architecture")
    text(spec["context"])
    require(isinstance(spec["components"],list) and spec["components"],"Specify components")
    components={}
    for item in spec["components"]:
        require(isinstance(item.get("interfaces",[]),list),"Use a list of interfaces")
        name=identifier(item["id"])
        require(name not in components,"Duplicate component")
        text(item["responsibility"])
        for interface in item.get("interfaces",[]):
            identifier(interface)
        components[name]=set()
    forbidden={(item["from"],item["to"]) for item in spec.get("forbidden",[])}
    for a,b in forbidden:
        require(a in components and b in components,"Unknown restricted component")
    for edge in spec.get("edges",[]):
        a,b=edge["from"],edge["to"]
        require(a in components and b in components and (a,b) not in forbidden,"Invalid dependency")
        components[a].add(b)
    tuple(TopologicalSorter(components).static_order())
    refs={d["id"]:get(project,d["id"],d["revision"]) for d in row["dependencies"]}
    requirements={key for key,r in refs.items() if r["type"] in KINDS}
    decisions={key for key,r in refs.items() if r["type"]=="adr"}
    require(requirements and set(spec["requirements"])==requirements,"Link exact requirement revisions")
    require(decisions and set(spec["decisions"])==decisions,"Link all required ADRs")
    for key in requirements:
        if key in project["requirements"]:
            require(project["requirements"][key]["adr"] in decisions,"Missing execution ADR")
    for key in decisions:
        model(project,refs[key])
    return components


def diagram(project,row):
    graph=model(project,row)
    require(graph,"No architecture graph")
    nodes={key:"n"+str(i) for i,key in enumerate(graph)}
    lines=["flowchart LR"]
    lines.extend(f'  {nodes[key]}["{escape(key)}"]' for key in nodes)
    lines.extend(f"  {nodes[a]} --> {nodes[b]}" for a in graph for b in sorted(graph[a]))
    return "\n".join(lines)


def report(root,project,validate=False):
    architectures=latest(project,{"architecture"})
    mappings={key:[] for key in project["requirements"]}
    errors={}
    for key,row in architectures.items():
        try:
            model(project,row)
            approved(root,project,row)
        except (ValueError,KeyError,TypeError,AttributeError,OSError) as error:
            errors[key]=str(error)
            continue
        for req in row["metadata"]["requirements"]:
            if req in mappings:
                mappings[req].append(key)
    gaps=[key for key,ids in mappings.items() if not ids]
    if validate:
        require(not gaps and not errors,f"Architecture gaps {gaps}, errors {errors}")
    return dict(coverage=mappings,gaps=gaps,errors=errors)


def command(root,project,args):
    from .checks import architecture
    match args:
        case [] | ["conformance"]:
            architecture(root,project["policy"],head(root))
            if args:
                report(root,project,True)
            return dict(revision=head(root),result="pass")
        case ["list"]:
            return latest(project,{"architecture","adr"})
        case ["diagram",key]:
            return diagram(project,get(project,key))
        case ["validate"] | ["coverage"]:
            return report(root,project,args==["validate"])
        case _:
            raise ValueError("Unknown architecture operation")
