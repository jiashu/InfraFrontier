"""Read-only GitHub issue proposals and exact-revision workflow checks."""
import json
import re
import subprocess
from .model import now, require


def repository(value):
    require(isinstance(value,str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_][A-Za-z0-9_.-]*",value),
            "Expected GitHub OWNER/REPO")
    return value


def policy(config):
    require(isinstance(config,dict) and config.keys()=={"repository","base_branch","workflow_ids","event"},
            "Configure repository, base_branch, workflow_ids and event")
    repository(config["repository"])
    ids = config["workflow_ids"]
    require(isinstance(ids,list) and ids and all(type(i) is int and i>0 for i in ids)
            and len(ids)==len(set(ids)), "Supply distinct numeric workflow IDs")
    require(config["event"] in ("push","pull_request") and isinstance(config["base_branch"],str)
            and config["base_branch"].strip(),"Invalid workflow event or base branch")
    return config


def get(repo, endpoint, pages=False):
    cmd = ["gh","api","--hostname","github.com","--method","GET"]
    if pages:
        cmd += ["--paginate","--slurp"]
    result = subprocess.run(cmd+["repos/"+repository(repo)+"/"+endpoint],
                            capture_output=True,text=True,timeout=60)
    require(result.returncode==0, "GitHub GET failed. Check repository access and gh authentication")
    return json.loads(result.stdout)


def proposals(repo, milestone):
    from .adapters import issue_rows
    pages = get(repo,"issues?state=open&per_page=100",pages=True)
    issues = [item for page in pages for item in page if "pull_request" not in item]
    return dict(repository=repo,proposals=issue_rows(issues,milestone))


def workflows(repo):
    pages = get(repo,"actions/workflows?per_page=100",pages=True)
    return [dict(id=w["id"],name=w["name"],path=w["path"],state=w["state"])
            for page in pages for w in page["workflows"]]


def pull(repo, number):
    require(re.fullmatch("[1-9][0-9]*",str(number)), "Expected a pull request number")
    pr = get(repo,"pulls/"+str(number))
    require(pr["number"]==int(number) and pr["base"]["repo"]["full_name"].lower()==repo.lower(),
            "Wrong pull request")
    return dict(number=pr["number"], state=pr["state"], draft=pr["draft"],
                base=pr["base"]["ref"],branch=pr["head"]["ref"],revision=pr["head"]["sha"],
                source=(pr["head"]["repo"] or {}).get("full_name"))


def workflow_runs(repo,sha):
    require(re.fullmatch("[0-9a-f]{40}",sha),"Expected a full GitHub commit SHA")
    pages = get(repo,f"actions/runs?head_sha={sha}&per_page=100",pages=True)
    runs = [run for page in pages for run in page["workflow_runs"]]
    require(pages and pages[0]["total_count"]==len(runs) and len({r["id"] for r in runs})==len(runs),
            "Incomplete or changing workflow results")
    return runs


def inspect_runs(repo,sha):
    fields = ("workflow_id","id","head_sha","head_branch","event","status","conclusion","run_number","run_attempt")
    return [{key:run[key] for key in fields} for run in workflow_runs(repo,sha) if run["head_sha"]==sha]


def verify(config, number, sha):
    repo = policy(config)["repository"]
    if number=="auto":
        require(re.fullmatch("[0-9a-f]{40}",sha),"Expected candidate SHA")
        pages = get(repo,f"commits/{sha}/pulls?per_page=100",pages=True)
        matches = [pr["number"] for page in pages for pr in page
                   if pr["state"]=="open" and pr["draft"] is False and pr["head"]["sha"]==sha
                   and pr["base"]["ref"]==config["base_branch"]
                   and (pr["head"]["repo"] or {}).get("full_name","").lower()==repo.lower()]
        require(len(matches)==1,"Expected exactly one matching open PR")
        number = matches[0]
    pr = pull(repo,number)
    require(pr["state"]=="open" and pr["draft"] is False and pr["base"]==config["base_branch"]
            and pr["revision"]==sha and (pr["source"] or "").lower()==repo.lower(),
            "Expected an open same-repository PR with matching head and target")
    runs = workflow_runs(repo,sha)
    evidence = []
    for workflow in config["workflow_ids"]:
        matches = [run for run in runs if run["workflow_id"]==workflow and run["head_sha"]==sha
                   and run["head_branch"]==pr["branch"] and run["event"]==config["event"]
                   and run["repository"]["full_name"].lower()==repo.lower()
                   and (run.get("head_repository") or {}).get("full_name","").lower()==repo.lower()
                   and (config["event"]=="push" or any(ref["number"]==pr["number"]
                        for ref in run["pull_requests"]))]
        require(matches,f"Missing workflow {workflow} on candidate")
        latest = max(matches,key=lambda run:(run["run_number"],run["run_attempt"]))
        require(latest["status"]=="completed" and latest["conclusion"]=="success",
                f"Workflow {workflow} is pending or unsuccessful")
        evidence.append({k:latest[k] for k in ("workflow_id","id","run_number","run_attempt","conclusion")})
    require(pull(repo,number)==pr,"Pull request changed during verification")
    return dict(policy=config,pr=pr,runs=evidence,checked_at=now())
