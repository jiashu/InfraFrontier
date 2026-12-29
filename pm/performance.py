"""Current-cycle outcomes. Only recorded coordinator acceptance counts as success."""
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
import re
from statistics import median
from .model import require

RESOLVED = ("accepted","rejected","recovered","stopped")


def runtime_signature(options):
    keys = ("model","base_url","fixture_port","max_model_calls","max_tool_calls","max_tokens",
            "repair_checks","max_repairs","checks","profile","permission_mode")
    identity = {key:options[key] for key in keys if key in options}
    return hashlib.sha256(json.dumps(identity,sort_keys=True).encode()).hexdigest()


def observation(root,lease,task):
    require(re.fullmatch("[0-9a-f]{20}",lease),"Invalid dispatch lease")
    log = root/".project/artifacts/runtimes"/(lease+".jsonl")
    try:
        if log.is_symlink() or not log.is_file():
            return {}
        first = last = execution = None
        with log.open("rb") as stream:
            for line in stream:
                if not line.endswith(b"\n"):
                    break
                event = json.loads(line)
                first = first or event
                require(event["lease"]==lease and event["task"]==task and
                        event["runtime"]==first["runtime"],"Inconsistent worker record")
                if event["event"]=="execution":
                    execution = event
                last = event
        if not first or first["event"]!="started":
            return {}
        runtime = first["runtime"]
        require(runtime in ("native","dsh","codex","ssh","subprocess"),"Unknown runtime")
        info = dict(runtime=runtime,signature=first["details"].get("signature"),stopped=last["event"]=="stopped")
        if execution:
            tokens = execution["details"].get("usage",{}).get("tokens")
            if type(tokens) is int and tokens>0:
                info["tokens"] = tokens
            elapsed = (datetime.fromisoformat(execution["at"])-datetime.fromisoformat(first["at"])).total_seconds()
            if elapsed>=0:
                info["seconds"] = elapsed
        return info
    except (OSError,ValueError,KeyError,TypeError,AttributeError):
        return {}


def attempts(root,project):
    require(project.get("managed"),"Managed project required")
    rows,latest = [],{}
    events = project["events"]
    start = max((i+1 for i,e in enumerate(events) if e["action"]=="cycle"),default=0)
    for event in events[start:]:
        task = event["id"]
        action = event["action"]
        if action=="dispatch":
            lease = event["detail"]
            info = observation(root,lease["id"],task)
            row = dict(task=task,inputs=lease["inputs"],base=lease["base"],runtime="unknown",
                       outcome="pending",submitted=False,started=event["at"])
            row.update(info)
            if info.get("stopped"):
                row["outcome"]="stopped"
            rows.append(row)
            latest[task] = row
        elif task in latest:
            row = latest[task]
            if action=="submit":
                row.update(submitted=True,outcome="pending")
            elif event.get("accepted") is True:
                row["outcome"]="accepted"
                seconds = (datetime.fromisoformat(event["at"])-datetime.fromisoformat(row["started"])).total_seconds()
                if seconds>=0:
                    row["lead_seconds"] = seconds
            elif action=="recover":
                row["outcome"]="recovered"
            elif action=="reject":
                row["outcome"]="rejected"
            elif action=="invalidate" and row["outcome"]=="pending":
                row["outcome"]="invalidated"
    return rows


def summary(rows):
    counts = Counter(row["outcome"] for row in rows)
    resolved = sum(counts[k] for k in RESOLVED)
    times = [r["seconds"] for r in rows if "seconds" in r]
    lead = [r["lead_seconds"] for r in rows if "lead_seconds" in r]
    tokens = [r["tokens"] for r in rows if "tokens" in r]
    return dict(attempts=len(rows),submitted=sum(r["submitted"] for r in rows),
                outcomes=dict(counts),resolved=resolved,
                acceptance_rate=counts["accepted"]/resolved if resolved else None,
                timed_attempts=len(times),median_execution_seconds=median(times) if times else None,
                median_dispatch_to_acceptance_seconds=median(lead) if lead else None,
                attempts_with_tokens=len(tokens),total_tokens=sum(tokens) if rows and len(tokens)==len(rows) else None)


def report(root,project):
    return summary_by_runtime(attempts(root,project))


def summary_by_runtime(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["runtime"]].append(row)
    return dict(scope="current cycle",overall=summary(rows),
                runtimes={key:summary(group) for key,group in groups.items()})


def select(project,task,candidates,options,rows,minimum,prices=None):
    """Use the first choice until every eligible adapter has comparable history."""
    target = project["tasks"][task]
    comparable = []
    for row in rows:
        prior = project["tasks"].get(row["task"])
        if not prior or row["base"]!=project["base"]:
            continue
        if any(prior[k]!=target[k] for k in ("component","risk","autonomy")):
            continue
        if row["inputs"]!={k:project["requirements"][k]["revision"] for k in target["requirements"]}:
            continue
        comparable.append(row)
    scores,costs = {},{}
    for name in candidates:
        signature = runtime_signature(options[name])
        cohort = [r for r in comparable if r["runtime"]==name and r.get("signature")==signature]
        stats = summary(cohort)
        if prices:
            from .validators import number
            price = prices.get(name)
            require(number(price) and price>=0,"Specify a nonnegative blended price for each candidate")
            completed = summary([r for r in cohort if r["outcome"] in RESOLVED])
            accepted = completed["outcomes"].get("accepted",0)
            if accepted and completed["total_tokens"] is not None:
                costs[name] = price*completed["total_tokens"]/1_000_000/accepted
        scores[name] = dict(resolved=stats["resolved"],acceptance_rate=stats["acceptance_rate"])
    ready = all(s["resolved"]>=minimum for s in scores.values())
    choice = max(candidates,key=lambda k:scores[k]["acceptance_rate"]) if ready else candidates[0]
    reason = "acceptance rate" if ready else "insufficient history"
    if ready:
        tied = [k for k in candidates if scores[k]["acceptance_rate"]==scores[choice]["acceptance_rate"]]
        if len(tied)>1 and all(k in costs for k in tied):
            choice = min(tied,key=costs.get)
            reason = "estimated cost per accepted attempt"
    return choice,dict(reason=reason,scores=scores,estimated_usd_per_accepted=costs)
