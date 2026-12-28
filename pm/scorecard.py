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
        require(row["accepted"]>0 and row["engineering_days"]>0,"Missing denominator")
        rates={}
        for key in ("checks","reviews","faults","recovery"):
            passed,total=row[key]
            require(0<=passed<=total,"Invalid coverage")
            rates[key]=passed/total if total else None
        costs={k:row[k]/row["accepted"] for k in ("human_minutes","tokens","rework","escapes")}
        if "device_hours" in row:
            costs["device_hours"]=row["device_hours"]/row["accepted"]
        result[name]=dict(accepted_per_day=row["accepted"]/row["engineering_days"],coverage=rates,per_change=costs,
                          gates=all(v==1 for v in rates.values()) and all(row[k]==0 for k in ("critical","unauthorized","regressions")))
    unit=result[base]["per_change"]["human_minutes"]
    require(unit>0,"Baseline intervention time is zero")
    for row in result.values():
        row["time_saved"]=1-row["per_change"]["human_minutes"]/unit
        row["throughput_gain"]=row["accepted_per_day"]/result[base]["accepted_per_day"]-1
        row["meets_pilot_targets"]=row["gates"] and row["time_saved"]>=.30-1e-10 and row["throughput_gain"]>=.20-1e-10
    return result
