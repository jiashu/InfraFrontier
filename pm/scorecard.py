"""Compare matched pilot cohorts without attributing simulated results to real work."""
from .model import require


def compare(data):
    base=data["baseline"]
    cohorts=data["cohorts"]
    require(base in cohorts and len(cohorts)>1,"Provide baseline and at least one comparison")
    reference=cohorts[base]
    dimensions=[k for k in ("environment","hardware") if any(k in row for row in cohorts.values())]
    require(dimensions and all(reference.get(k) for k in dimensions),"Specify the execution environment or hardware")
    result={}
    for name,row in cohorts.items():
        require(row["workload"]==cohorts[base]["workload"] and all(row.get(k)==reference[k] for k in dimensions),"Unmatched workloads or execution environments")
        require(row["accepted"]>=0 and row["engineering_days"]>0,"Missing denominator")
        rates={}
        for key in ("checks","reviews","faults","recovery"):
            passed,total=row[key]
            require(0<=passed<=total,"Invalid coverage")
            rates[key]=passed/total if total else None
        accepted = row["accepted"]
        attempts = row.get("attempts")
        require(attempts is None or attempts >= accepted, "Invalid attempt count")
        costs = {k:row[k]/accepted if accepted else None for k in
                 ("human_minutes","tokens","rework","escapes","cost") if k in row}
        if "device_hours" in row:
            costs["device_hours"]=row["device_hours"]/accepted if accepted else None
        result[name]=dict(accepted_per_day=row["accepted"]/row["engineering_days"],coverage=rates,per_change=costs,
                          acceptance_rate=accepted/attempts if attempts else None,
                          failures=row.get("failures",{}),gates=accepted>0 and all(v==1 for v in rates.values()) and all(row[k]==0 for k in ("critical","unauthorized","regressions")))
    unit=result[base]["per_change"]["human_minutes"]
    baseline_rate = result[base]["accepted_per_day"]
    for row in result.values():
        minutes = row["per_change"]["human_minutes"]
        saved = 1-minutes/unit if unit and minutes is not None else None
        gain = row["accepted_per_day"]/baseline_rate-1 if baseline_rate else None
        row.update(time_saved=saved, throughput_gain=gain,
                   meets_pilot_targets=row["gates"] and saved is not None and gain is not None
                   and saved>=.30-1e-10 and gain>=.20-1e-10)
    return result
