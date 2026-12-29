"""Compare matched trial records without inferring missing measurements."""
from collections import Counter
import math
from statistics import median


def summarize(rows, scripted, prices=None):
    if not rows:
        raise ValueError("Empty trial set")
    summary = dict(scripted=scripted, simulated_review=True, cohorts={})
    inputs, workloads = {}, {}
    for row in rows:
        key = row["task"], row["repetition"]
        seen = workloads.setdefault(row["runtime"],set())
        if key in seen:
            raise ValueError("Duplicate runtime trial")
        seen.add(key)
        sha = row.get("input_commit")
        if sha and inputs.setdefault(key,sha) != sha:
            raise ValueError("Mismatched input commits")
    if any(keys != next(iter(workloads.values())) for keys in workloads.values()):
        raise ValueError("Mismatched trial sets")
    for name in workloads:
        group = [r for r in rows if r["runtime"] == name]
        successes = sum(r["accepted"] for r in group)
        times = sorted(r["elapsed_seconds"] for r in group)
        tokens = [r.get("usage",{}).get("tokens") for r in group]
        measured = [v for v in tokens if type(v) is int and v>0]
        total = sum(measured) if len(measured)==len(group) else None
        price = (prices or {}).get(name)
        cost = None
        if price is not None and not scripted and total is not None:
            if type(price) not in (int,float) or not math.isfinite(price) or price<0:
                raise ValueError("Invalid blended price per million tokens")
            cost = total*price/1_000_000
        summary["cohorts"][name] = dict(
            attempts=len(group),accepted=successes,acceptance_rate=successes/len(group),
            failures=dict(Counter(r.get("stage","setup") for r in group if not r["accepted"])),
            total_seconds=round(sum(times),3),median_seconds=median(times),
            p95_seconds=times[math.ceil(.95*len(times))-1],tokens=total,
            trials_with_usage=len(measured),estimated_cost_usd=cost,
            estimated_usd_per_accepted=cost/successes if successes and cost is not None else None,
            human_minutes=None)
    return summary
