"""Independent deterministic replay of a finite transfer trace."""
from pm.model import require


def replay(data):
    transfers={}
    sources={}
    stale=0
    for pos,e in enumerate(data["events"],1):
        kind=e["event"]
        key=e["id"]
        def check(valid,reason):
            require(valid,f"Event {pos} {kind} {key}: {reason}")
        if kind=="publish":
            check(key not in sources,"duplicate version")
            sources[key]=dict(closed=False,retired=False,drained=False,readers=set(),writer=None)
            continue
        if kind in ("read","exit","close","retire","drain","write_lease","overwrite"):
            s=sources[key]
            if kind=="read":
                check(not s["closed"],"late reader")
                check(e["reader"] not in s["readers"],"duplicate reader")
                s["readers"].add(e["reader"])
            elif kind=="exit":
                check(e["reader"] in s["readers"] and e["reader"] not in transfers,"invalid reader release")
                s["readers"].remove(e["reader"])
            elif kind=="close":
                s["closed"]=True
            elif kind=="retire":
                check(s["closed"],"retirement with admission open")
                s["retired"]=True
            elif kind=="drain":
                s["drained"]=True
            else:
                check(s["closed"] and s["retired"] and s["drained"] and not s["readers"],"source still protected")
                check(bool(e["writer"]),"missing writer")
                if kind=="write_lease":
                    check(s["writer"] is None,"exclusive lease busy")
                    s["writer"]=e["writer"]
                else:
                    check(s["writer"]==e["writer"],"missing exclusive write lease")
            continue
        if kind=="start":
            s=sources[e["source"]]
            check(e["mode"] in ("push","pull") and e["grant"] is True,"mode or grant")
            check(not s["closed"] and key not in transfers and key not in s["readers"],"admission or duplicate ID")
            check(not e.get("early") or e["independent"] or data["contract"]==3,"unsupported early request")
            check(data["contract"] in (2,3),"unsupported contract")
            s["readers"].add(key)
            transfers[key]=dict(source=e["source"],epoch=e["epoch"],actor="source" if e["mode"]=="push" else "destination",
                early=e.get("early",False) and e["independent"],independent=e["independent"],S=False,V=False,
                complete=False,released=False,acquired=False,failed=False)
            continue
        t=transfers[key]
        if e["epoch"]!=t["epoch"] or kind=="release" and t["released"]:
            stale+=1
            continue
        if kind=="S":
            check(t["independent"],"no independent source signal")
            t["S"]=True
        elif kind=="V":
            check(not t["failed"],"failed transfer")
            t["V"]=True
        elif kind=="joint":
            check(not t["failed"],"failed transfer")
            t["S"]=t["V"]=True
        elif kind=="complete":
            check(not t["failed"] and not t["complete"] and t["S"] and t["V"] and e["actor"]==t["actor"],"invalid completion")
            t["complete"]=True
        elif kind=="release":
            check(e["source"]==t["source"] and t["S"] and (t["early"] or t["complete"] or t["failed"]),"no matching release proof")
            sources[t["source"]]["readers"].remove(key)
            t["released"]=True
        elif kind=="acquire":
            check(t["V"] and not t["failed"] and e["read_lease"] is True,"visibility or lease missing")
            t["acquired"]=True
        elif kind=="consume":
            check(t["acquired"] and not t["failed"] and e["read_lease"] is True,"consumption before acquire")
        elif kind in ("cancel","fail"):
            check(not t["complete"] and not t["V"] and e["quiesced"] is True,"failure without quiescence")
            t["failed"]=t["S"]=True
        else:
            raise ValueError("Unknown event "+kind)
    require(transfers and all((t["complete"] or t["failed"]) and t["released"] for t in transfers.values()),"Incomplete trace or outstanding leases")
    return dict(events=len(data["events"]),transfers=len(transfers),ignored=stale,result="pass")
