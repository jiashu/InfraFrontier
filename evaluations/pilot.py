"""Local CPU contract pilot. Use only trusted workers and disposable environments."""
import argparse
from .metrics import summarize
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import random
import subprocess
import sys
import threading
import time
import yaml

ROOT = Path(__file__).resolve().parents[1]
# Each input is a list of integers. Expected outputs are computed outside the checkout.
CASES = {
    "alignment": ("Round each nonnegative size up to a multiple of 16", "[(i+15)//16*16 for i in x]"),
    "pages": ("Count 4 KiB pages for each nonnegative byte count", "[(i+4095)//4096 for i in x]"),
    "offsets": ("Return exclusive prefix sums", "[sum(x[:i]) for i in range(len(x))]"),
    "strides": ("Return contiguous row-major strides in elements for these dimensions", "[__import__('math').prod(x[i+1:]) for i in range(len(x))]"),
    "ring": ("Return each slot's successor modulo 8", "[(i+1)%8 for i in x]"),
    "shards": ("Assign each index to its rank modulo 3", "[i%3 for i in x]"),
    "int8": ("Saturate integers to signed int8", "[min(127,max(-128,i)) for i in x]"),
    "relu": ("Apply integer ReLU elementwise", "[max(0,i) for i in x]"),
    "fusion": ("Compute max(0,2*i+3) elementwise", "[max(0,2*i+3) for i in x]"),
    "dedup": ("Remove repeated IDs keeping first occurrence", "list(dict.fromkeys(x))"),
    "reclaim": ("Keep only even IDs in their original order", "[i for i in x if i%2==0]"),
    "ordering": ("Sort IDs descending retaining duplicates", "sorted(x,reverse=True)"),
}


def trial(folder, case, runtime, rep, config):
    title, expression = CASES[case]
    run = folder/f"{case}-{rep}-{runtime}"
    repo = run/"repo"
    repo.mkdir(parents=True)
    row = dict(task=case, runtime=runtime, repetition=rep, accepted=False, simulated_review=True)
    start = time.monotonic()

    def cli(*args, actor=None):
        cmd = [sys.executable, str(ROOT/"infrafrontier"), "--root", str(repo), "--json"]
        if actor:
            cmd += ["--owner-key" if actor=="owner" else "--actor-key", str(run/actor)]
        proc = subprocess.run(cmd+list(map(str,args)), capture_output=True, text=True)
        if proc.returncode:
            (run/"failure.log").write_text(proc.stderr)
            raise RuntimeError(args[0])
        return json.loads(proc.stdout)

    def git(*args):
        subprocess.run(["git","-C",str(repo),*args],check=True,
                       env=dict(os.environ, GIT_AUTHOR_DATE="2026-01-01T00:00:00Z",
                                GIT_COMMITTER_DATE="2026-01-01T00:00:00Z"))

    server = None
    try:
        git("init","-q")
        git("config","user.email","pilot@example.invalid")
        git("config","user.name","Pilot")
        cli("init",case)
        (repo/".project/owner.key").rename(run/"owner")
        cli("bootstrap","runtime",actor="owner")
        git("add",".agents",".engineering","docs","AGENTS.md")
        git("commit","-qm","Pilot inputs")
        baseline = yaml.safe_load((ROOT/"examples/reference/baseline.yaml").read_text())
        baseline["milestones"]["M1"].update(goal=case,criteria=title)
        baseline["tasks"]["T01"].update(title=title,paths=["src/kernel.py"])
        baseline["requirements"]["FR-01"].update(contract=case+"@1",scenario=title,
            acceptance="Implement solve(x) in src/kernel.py. Return a list for any integer list x, including empty.")
        (run/"baseline.yaml").write_text(yaml.safe_dump(baseline))
        cli("baseline",run/"baseline.yaml",actor="owner")
        for actor in ("ci","review"):
            cli("enroll",actor,actor,run/actor,actor="owner")
        if config is None:
            from .fixture import Endpoint, ThreadingHTTPServer
            server = ThreadingHTTPServer(("127.0.0.1",0),Endpoint)
            server.target = "src/kernel.py"
            server.code = "def solve(x):\n    return "+expression+"\n"
            threading.Thread(target=server.serve_forever,daemon=True).start()
            settings = dict(enabled=True,model="deepseek-v4-flash",credential_env="IF_SCRIPTED",
                            base_url=f"http://127.0.0.1:{server.server_port}")
            if runtime == "codex":
                settings = dict(enabled=True,model="gpt-5.4",fixture_port=server.server_port)
            config = dict(runtimes={runtime:settings})
        selected = dict(runtimes={runtime:config["runtimes"][runtime]},execution=config.get("execution",{}))
        (repo/".project/runtimes.yaml").write_text(yaml.safe_dump(selected))
        row["model"] = config["runtimes"][runtime].get("model","default")
        row["input_commit"] = subprocess.check_output(
            ["git","-C",str(repo),"rev-parse","HEAD"],text=True).strip()
        row["stage"] = "execution"
        sha = cli("--runtime",runtime,"run","T01","worker")["revision"]
        lease = cli("status")["tasks"]["T01"]["lease"]
        row.update(stage="verification",revision=sha,input_commit=lease["input_commit"])
        inputs = [[],[0],[1,1,4,7,8],[16,17,4095,4096,4097],[2,3,5]]
        if case in ("int8","relu","fusion"):
            inputs.append([-900,-128,-2,-1,127,128])
        # The reference expressions above are static repository fixtures, never model output.
        checks = [(x,eval(expression,{"x":x})) for x in inputs]
        code = 'import runpy;f=runpy.run_path("src/kernel.py")["solve"];assert all(f(x)==y for x,y in '+repr(checks)+')'
        plan = dict(revision=sha,requirements={"FR-01":1},
                    checks=dict(contract=dict(environment="simulator",argv=[sys.executable,"-I","-c",code])))
        (run/"plan.json").write_text(json.dumps(plan))
        cli("collect",lease["path"],run/"plan.json",run/"manifest.json")
        cli("attest","T01",run/"manifest.json",actor="ci")
        row["stage"] = "review"
        cli("review","T01",sha,actor="review")
        row.update(accepted=True,stage="done")
    except (RuntimeError, subprocess.CalledProcessError) as error:
        row["failure"] = type(error).__name__
    finally:
        row["elapsed_seconds"] = round(time.monotonic()-start,3)
        if server:
            server.shutdown()
            server.server_close()
    for log in (repo/".project/artifacts/runtimes").glob("*.jsonl"):
        for line in log.read_text().splitlines():
            event = json.loads(line)
            if event["event"]=="execution":
                row["usage"] = event["details"]["usage"]
                row["reason"] = event["details"]["reason"]
    return row


def require_pair(options):
    if set(options)!={"native","dsh"}:
        raise ValueError("Enable exactly native and dsh")
    for key in ("model","base_url"):
        if options["native"][key]!=options["dsh"][key]:
            raise ValueError("Matched pair requires the same "+key)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output",type=Path)
    parser.add_argument("--matched-pair",action="store_true",help="Require identical native and DSH model and endpoint")
    parser.add_argument("--preflight",action="store_true",help="Check configuration without starting trials")
    parser.add_argument("--live-config",type=Path,help="Use real providers and execute generated code locally")
    parser.add_argument("--repeats",type=int,default=3)
    parser.add_argument("--jobs",type=int,default=1)
    parser.add_argument("--include-codex",action="store_true",help="Add Codex CLI to scripted trials")
    parser.add_argument("--case",choices=CASES)
    args = parser.parse_args()
    config = yaml.safe_load(args.live_config.read_text()) if args.live_config else None
    if args.live_config and not config:
        parser.error("Missing live configuration")
    if config:
        from runtimes.registry import resolve
        names = [n for n in ("native","dsh","codex") if config["runtimes"].get(n,{}).get("enabled")]
        resolved = {}
        for n in names:
            if "fixture_port" in config["runtimes"][n]:
                parser.error("Fixture ports are reserved for scripted runs")
            try:
                resolved[n] = resolve(config,n)[1]
            except ValueError as error:
                parser.error(str(error))
        if args.matched_pair:
            try:
                require_pair(resolved)
            except ValueError as error:
                parser.error(str(error))
    else:
        names = ["native","dsh"]
        if args.include_codex and args.matched_pair:
            parser.error("Matched comparisons use only native and DSH")
        if args.include_codex:
            import shutil
            if not shutil.which("codex"):
                parser.error("Install Codex CLI")
            names.append("codex")
        os.environ["IF_SCRIPTED"] = "local-test"
        from runtimes.registry import DSH
        DSH().preflight({})
    if not names or min(args.repeats,args.jobs)<1:
        parser.error("Enable at least one runtime and positive jobs/repeats")
    if args.preflight:
        print(json.dumps(dict(runtimes=names,scripted=config is None,matched_pair=args.matched_pair,
                              trials=len(names)*args.repeats*(1 if args.case else len(CASES)))))
        return
    folder = args.output.resolve()
    folder.mkdir(mode=0o700,parents=True,exist_ok=False)
    trials = [(folder,c,n,i,config) for c in ([args.case] if args.case else CASES)
              for i in range(args.repeats) for n in names]
    random.Random(42).shuffle(trials)

    with ThreadPoolExecutor(args.jobs) as pool, (folder/"trials.jsonl").open("x") as log:
        rows = []
        for row in pool.map(lambda a:trial(*a),trials):
            print(json.dumps(row),file=log,flush=True)
            rows.append(row)
    summary = summarize(rows,config is None,(config or {}).get("usd_per_million_tokens"))
    summary["matched_pair"] = args.matched_pair
    summary["models"] = {r["runtime"]:r.get("model") for r in rows}
    (folder/"summary.json").write_text(json.dumps(summary,indent=2))
    print(json.dumps(summary,indent=2))
    if (not config or args.matched_pair) and not all(r["accepted"] for r in rows):
        sys.exit(1)


if __name__ == "__main__":
    main()
