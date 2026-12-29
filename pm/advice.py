"""Static, review-only suggestions. Never import target code or apply notes."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import re

from .engineering import load
from .model import require
from .proposals import contract, fingerprint


def import_plan(root,baseline):
    from graphlib import TopologicalSorter,CycleError
    result = deepcopy(baseline)
    tasks = result["tasks"]
    modules = {}
    files = []
    for key,t in tasks.items():
        for name in t["paths"]:
            path = (root/name).resolve()
            require(path.is_relative_to(root),"Scope leaves project")
            if path.suffix!=".py" or not path.is_file():
                continue
            parts = path.relative_to(root).with_suffix("").parts
            package = parts[-1]=="__init__"
            module = ".".join(parts[:-1] if package else parts)
            require(module and module not in modules,"Ambiguous module")
            modules[module] = key
            files.append((key,path,parts[:-1]))
    for key,path,package in files:
        deps = set()
        for node in ast.walk(ast.parse(path.read_bytes(),filename=str(path))):
            if isinstance(node,ast.Import):
                names = [x.name for x in node.names]
            elif isinstance(node,ast.ImportFrom):
                prefix = list(package[:len(package)+1-node.level]) if node.level else []
                if node.module:
                    prefix.append(node.module)
                names = [".".join(prefix+[x.name]) for x in node.names]
            else:
                continue
            for name in names:
                while name:
                    if name in modules and modules[name]!=key:
                        deps.add(modules[name])
                    name = name.rpartition(".")[0]
        prior = tasks[key].get("deps",[])
        require(set(prior)<=tasks.keys(),"Unknown dependency")
        tasks[key]["deps"] = prior+sorted(deps.difference(prior))
    try:
        graph = {k:t.get("deps",[]) for k,t in tasks.items()}
        require(all(set(d)<=tasks.keys() for d in graph.values()),"Unknown dependency")
        list(TopologicalSorter(graph).static_order())
    except CycleError:
        raise ValueError("Imports introduce a task cycle. Review scopes manually.") from None
    return result


def search(rule,folder,query):
    terms = set(re.findall(r"\w+",query.casefold()))
    require(terms and folder.is_dir(),"Provide a guidance directory and query")
    matches = []
    for path in sorted(folder.glob("*.json")):
        if path.is_symlink() or not path.is_file() or path.stat().st_size>32768:
            continue
        try:
            bundle = json.loads(path.read_bytes())
            data = bundle["payload"]
            if data["version"]!=1 or data["contract"]!=contract(rule) or fingerprint(data)!=bundle["sha256"]:
                continue
            hits = terms.intersection(re.findall(r"\w+",data["note"].casefold()))
            if hits:
                matches.append(dict(file=path.name,sha256=bundle["sha256"],terms=sorted(hits)))
        except (ValueError,KeyError,TypeError,AttributeError):
            continue
    return sorted(matches,key=lambda item:-len(item["terms"]))


def advise(root,args):
    if len(args)==2 and args[0]=="imports":
        return import_plan(root.resolve(),load(args[1]))
    require(len(args)==4 and args[0]=="notes","Use advise imports BASELINE or advise notes REQUIREMENT DIRECTORY QUERY")
    rule = load(root/".project/project.yaml")["requirements"][args[1]]
    return search(rule,Path(args[2]),args[3])
