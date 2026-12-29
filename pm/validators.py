"""Deterministic validation of reviewed JSON check contracts and measured output."""
import json
import math
from statistics import median

from .model import require


def number(value):
    return type(value) is int or (type(value) is float and math.isfinite(value))


def vector(values):
    return isinstance(values, list) and values and all(number(v) for v in values)


def valid_spec(spec, environment):
    require(isinstance(spec, dict), "Expected a validator mapping")
    kind = spec["kind"]
    fields = {
        "numeric": {"expected","atol","rtol"},
        "ir": {"allowed_ops","required_ops"},
        "lifetime": {"buffers"},
        "collective": {"ranks","epochs"},
        "benchmark": {"workload","unit","min_samples","maximum"},
        "hardware": {"device","driver"},
    }
    require(kind in fields and spec.keys() <= fields[kind] | {"kind"}, "Invalid validator or field")
    if environment in ("benchmark","hardware") or kind in ("benchmark","hardware"):
        require(environment == kind, "Validator environment mismatch")
    if kind == "numeric":
        require(vector(spec["expected"]), "Expected a nonempty finite reference vector")
        for key in ("rtol","atol"):
            value = spec.get(key,0)
            require(number(value) and value >= 0, "Invalid tolerance")
    elif kind == "ir":
        allowed = spec["allowed_ops"]
        required = spec.get("required_ops",[])
        require(isinstance(allowed,list) and allowed and isinstance(required,list) and
                all(isinstance(x,str) and x for x in allowed+required) and
                set(required) <= set(allowed), "Invalid operation list")
    elif kind in ("lifetime","collective"):
        for key in fields[kind]:
            require(type(spec[key]) is int and spec[key]>0, "Expected a positive count")
    elif kind == "benchmark":
        require(type(spec["min_samples"]) is int and spec["min_samples"]>=2 and
                number(spec["maximum"]) and spec["maximum"]>=0, "Invalid benchmark limits")
        require(all(isinstance(spec[k],str) and spec[k] for k in ("unit","workload")), "Missing workload or unit")
    elif kind == "hardware":
        require(all(isinstance(spec[k],str) and spec[k].strip() for k in fields[kind]), "Missing device identity")


def lifetime(events, buffers):
    require(isinstance(events,list) and events, "Missing lifetime trace")
    live, seen = {}, set()
    for event in events:
        key, op = event["buffer"], event["op"]
        require(isinstance(key,str) and key, "Missing buffer ID")
        if op == "allocate":
            require(key not in live, "Duplicate live allocation")
            live[key] = set()
            seen.add(key)
        elif op == "free":
            require(key in live and not live[key], "Invalid free or outstanding readers")
            del live[key]
        else:
            require(key in live and op in ("acquire","release"), "Operation on unallocated buffer")
            reader = event["reader"]
            require(isinstance(reader,str) and reader and
                    ((reader in live[key]) == (op=="release")), "Invalid reader lifetime")
            if op == "acquire":
                live[key].add(reader)
            else:
                live[key].remove(reader)
    require(not live and len(seen)==buffers, "Incomplete buffer trace")
    return dict(buffers=len(seen), events=len(events))


def validate(spec, environment, output):
    valid_spec(spec, environment)
    kind = spec["kind"]
    require(isinstance(output,dict), "Expected one JSON object")
    if kind == "numeric":
        actual, expected = output["values"], spec["expected"]
        require(vector(actual) and len(actual)==len(expected), "Invalid values or vector length")
        errors = [abs(a-b) for a,b in zip(actual,expected)]
        for i,(err,ref) in enumerate(zip(errors,expected)):
            bound = spec.get("atol",0) + spec.get("rtol",0)*abs(ref)
            require(number(bound) and err<=bound, f"Reference mismatch at element {i}")
        return dict(elements=len(errors),max_error=max(errors))
    if kind == "lifetime":
        return lifetime(output["events"], spec["buffers"])
    if kind == "collective":
        events = output["events"]
        require(isinstance(events,list) and len(events)==spec["ranks"]*spec["epochs"], "Incomplete collective")
        progress = {}
        for event in events:
            rank, epoch = event["rank"], event["epoch"]
            require(type(rank) is int and 0<=rank<spec["ranks"] and type(epoch) is int and
                    epoch==progress.get(rank,0) and epoch<spec["epochs"], "Invalid rank, duplicate or reordered epoch")
            progress[rank] = epoch+1
        return dict(participants=len(progress),epochs=spec["epochs"])
    if kind == "ir":
        args, nodes = output["inputs"], output["nodes"]
        require(isinstance(args,list) and all(isinstance(x,str) and x for x in args)
                and len(set(args))==len(args) and isinstance(nodes,list) and nodes, "Invalid IR graph")
        defined, ops = set(args), set()
        for node in nodes:
            name, op, inputs = node["id"], node["op"], node["inputs"]
            require(isinstance(name,str) and name and name not in defined and op in spec["allowed_ops"]
                    and isinstance(inputs,list) and set(inputs)<=defined, "Illegal operation or SSA use")
            defined.add(name)
            ops.add(op)
        require(output["result"] in defined-set(args) and set(spec.get("required_ops",[]))<=ops,
                "Missing result or required operation")
        return dict(nodes=len(nodes))
    if kind == "hardware":
        require(output.get("passed") is True and all(output[k]==spec[k] for k in ("device","driver")),
                "Hardware identity or result mismatch")
        return dict(device=output["device"],driver=output["driver"])
    times = output["measurements"]
    require(vector(times) and min(times)>=0 and len(times)>=spec["min_samples"] and
            output["unit"]==spec["unit"] and output["workload"]==spec["workload"], "Invalid benchmark measurements")
    observed = median(times)
    require(observed<=spec["maximum"], "Median exceeds benchmark limit")
    return dict(samples=len(times),observed=observed,unit=spec["unit"],workload=spec["workload"])


def from_artifact(data, spec, environment, revision, run, name):
    header, body = data.split(b"\n",1)
    identity = json.loads(header)
    require(identity["revision"]==revision and identity["run"]==run and identity["check"]==name, "Stale check log")
    return validate(spec,environment,json.loads(body))
