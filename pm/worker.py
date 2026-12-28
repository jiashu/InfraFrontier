"""Run an explicitly selected local worker without holding the project lock."""
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from .model import require


def run(root,args):
    task,worker,*command=args
    require(command,"Provide a worker executable and its arguments after --")
    cli=[sys.executable,str(Path(__file__).resolve().parents[1]/"infrafrontier"),"--root",str(root),"--json"]
    def call(*argv):
        p=subprocess.run(cli+list(argv),capture_output=True,text=True)
        require(p.returncode==0,p.stderr)
        return json.loads(p.stdout)
    data=call("dispatch",task,worker)
    lease=data["result"]
    row=data["tasks"][task]
    path=Path(lease["path"])
    log=root/".project"/("worker-"+lease["id"]+".log")
    contract=dict(task=row,requirements={k:data["trace"][k] for k in row["requirements"]})
    env={k:v for k,v in os.environ.items() if k in ("PATH","HOME","LANG","TMPDIR","VIRTUAL_ENV")}
    env["INFRAFRONTIER_TASK"]=json.dumps(contract)
    with log.open("xb") as out:
        proc=subprocess.Popen(command,cwd=path,env=env,start_new_session=True,stdout=out,stderr=subprocess.STDOUT)
        try:
            proc.wait(timeout=max(0,(datetime.fromisoformat(lease["expires"])-datetime.now(timezone.utc)).total_seconds()))
        except (subprocess.TimeoutExpired,KeyboardInterrupt):
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
            raise ValueError("Interrupted worker. Inspect "+str(log)+" and recover task "+task)
    require(proc.returncode==0,"Worker failed. Inspect "+str(log)+" before recovery")
    call("checkpoint",task,lease["id"],"Worker finished. Log "+log.name)
    if row["effective_autonomy"]=="L1":
        return dict(worktree=str(path),lease=lease["id"],status="owner handoff")
    return call("finish",task,lease["id"])["result"]
