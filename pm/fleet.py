"""Physical placement complements the scheduler's existing aggregate capacities."""
import re
from .model import require


def device_ids(ids):
    require(isinstance(ids,list) and all(isinstance(i,str) and re.fullmatch(r"[A-Za-z0-9_.-]+",i)
            for i in ids) and len(set(ids))==len(ids), "Use unique quoted device IDs")
    return ids


def configure(p, baseline):
    nodes = baseline.get("nodes",{})
    require(isinstance(nodes,dict),"Expected a node inventory")
    p["nodes"] = nodes
    for key in list(p["capacity"]):
        if key.startswith("remote."):
            del p["capacity"][key]
    for name,node in nodes.items():
        require(isinstance(name,str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*",name),
                "Invalid node name")
        require(type(node["slots"]) is int and node["slots"]>0, "Invalid node slots")
        devices = device_ids(node.get("devices",[]))
        p["capacity"]["remote."+name] = node["slots"]
        p["capacity"]["remote."+name+".devices"] = len(devices)
    if nodes and "devices" not in baseline.get("capacity",{}):
        p["capacity"]["devices"] = sum(len(node.get("devices",[])) for node in nodes.values())


def place(p, task):
    needs = dict(task.get("needs",{"agents":1}))
    require(not any(k.startswith("remote.") for k in needs), "Remote resources are derived from node")
    if "node" in task:
        node = task["node"]
        require(node in p["nodes"],"Unknown worker node")
        needs["remote."+node] = 1
        if "devices" in needs:
            key = "remote."+node+".devices"
            require(0 < needs["devices"] <= p["capacity"][key], "Node lacks requested devices")
            needs[key] = needs["devices"]
    task["needs"] = needs


def reserve(p, task):
    if "node" not in task:
        return {}
    node = task["node"]
    active = [t["lease"] for t in p["tasks"].values()
              if t["state"]=="Running" and t.get("node")==node]
    used = {i for lease in active for i in lease["devices"]}
    inventory = p["nodes"][node]
    slots = [i for i in range(inventory["slots"]) if all(l["slot"]!=i for l in active)]
    free = [i for i in inventory.get("devices",[]) if i not in used]
    count = task["needs"].get("devices",0)
    require(slots and len(free)>=count,"No available remote slot or accelerator")
    return dict(node=node,slot=slots[0],devices=free[:count])
