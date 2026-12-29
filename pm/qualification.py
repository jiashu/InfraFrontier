"""Evaluate pilot evidence without authorizing a deployment."""
from pathlib import Path
from .archive import checksum, drill
from .engineering import load
from .model import require
from .operations import assess
from .performance import report
from .scorecard import compare
from .validators import number


def pilot(data,revision,counts):
    require(data.get("revision")==revision and data.get("measured") is True,
            "Supply measured cohorts for the integrated revision")
    target = data["candidate"]
    base = data["baseline"]
    require(target!=base,"Choose a comparison cohort")
    for name in (base,target):
        row = data["cohorts"][name]
        require(row.get("workload") and row.get("hardware") and row["hardware"].lower()!="simulated",
                "Provide measured hardware and workload")
        require(all(number(row[k]) and row[k]>0 for k in ("engineering_days","human_minutes")),
                "Positive measured time required")
        require(type(row["accepted"]) is int and row["accepted"]>0 and
                type(row["attempts"]) is int and row["attempts"]>=row["accepted"],"Invalid pilot counts")
        for key in ("checks","reviews","faults","recovery"):
            require(all(type(n) is int for n in row[key]),"Expected integer coverage counts")
    row = data["cohorts"][target]
    require(row["attempts"]==counts["attempts"] and row["accepted"]==counts["outcomes"].get("accepted",0),
            "Pilot counts differ from coordinator history")
    scores = compare(data)
    return scores[target]


def matched(summary):
    if summary.get("scripted") is not False or summary.get("matched_pair") is not True:
        return False
    models = summary.get("models",{})
    groups = summary.get("cohorts",{})
    if set(groups)!={"native","dsh"} or not models.get("native") or models.get("native")!=models.get("dsh"):
        return False
    count = groups["native"].get("attempts")
    return type(count) is int and count>0 and all(
        group.get("attempts")==count and type(group.get("accepted")) is int
        and 0<group["accepted"]<=count and group.get("trials_with_usage")==count
        for group in groups.values())


def qualify(root,project,args):
    require(project.get("managed") and len(args) in (0,2,3),
            "Use qualify [ARCHIVE DIGEST [MEASURED_PILOT]] on a managed project")
    status = assess(root,project)
    metrics = report(root,project)
    integrated = project.get("integration")
    revision = integrated["revision"] if integrated else None
    from .engineering import validators
    checks = set()
    validated = set()
    for task,row in (integrated or {}).get("manifest",{}).get("tasks",{}).items():
        approved = validators(project,project["tasks"][task])
        for name,check in row["checks"].items():
            checks.add(name)
            rule = approved.get(name)
            if rule and rule.get("kind")==check["environment"] and check.get("validator")==rule:
                validated.add(rule["kind"])
    gates = dict(health=status["healthy"],integration=status["release_check"]["ready"],
                 independent_workflows=bool(integrated and project.get("github")),
                 hardware="hardware" in validated,benchmark="benchmark" in validated,
                 upstream_build="upstream-build" in checks,live_comparison=False,
                 recovery=False,pilot_targets=False,staging_receipt=False)
    for release in project["releases"].values():
        if (integrated and release["status"]=="closed" and release["integration"]==integrated
                and release["plan"].get("deployment",{}).get("environment")=="staging"
                and release.get("receipt",{}).get("status")=="closed"):
            gates["staging_receipt"]=True
    result = dict(revision=revision,checks=gates,metrics=metrics,health_faults=status["faults"],
                  integration_reason=status["release_check"]["reason"])
    if args:
        restored = drill(args[0],args[1])
        gates["recovery"] = (restored["revision"]==revision and
              checksum(Path(args[0])/"project.yaml")==checksum(root/".project/project.yaml"))
    if len(args)==3:
        require(revision,"Integrate the pilot revision first")
        data = load(args[2])
        outcome = pilot(data,revision,metrics["overall"])
        gates["live_comparison"] = matched(data.get("live_comparison",{}))
        result["pilot"]=outcome
        gates["pilot_targets"]=outcome["meets_pilot_targets"]
    missing = [k for k,v in gates.items() if not v]
    return dict(result,missing=missing,ready_for_review=not missing)
