"""Trusted SSH worker protocol. Only the remote operator selects executable argv."""
from base64 import b64decode, b64encode
from contextlib import ExitStack
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile

from pm.engineering import load
from pm.fleet import device_ids
from pm.model import require
from .base import Adapter, RuntimeResult

LIMIT = 64 * 1024 * 1024


def location(root, name):
    rel = Path(name)
    require(rel.parts and str(rel)==name and not rel.is_absolute() and ".." not in rel.parts
            and all(s.lower() not in (".git",".project") for s in rel.parts), "Invalid transfer path")
    target = root / rel
    require(target.resolve()==target, "Links cannot be transferred")
    return target


def files(root, names):
    result = {}
    total = 0
    for name in names:
        path = location(root,name)
        require(path.is_file(),"Transfer supports regular files only")
        total += path.stat().st_size
        require(total<=LIMIT,"Worker transfer exceeds 64 MiB")
        result[name] = [b64encode(path.read_bytes()).decode(), bool(path.stat().st_mode & 0o111)]
    return result


def install(root, changes, allowed=None):
    pending = []
    for name,value in changes.items():
        path = location(root,name)
        if allowed is not None:
            require(any(Path(name).is_relative_to(p) for p in allowed),"Outside task scope: "+name)
        if value is None:
            require(path.is_file(),"Missing deletion target")
            pending.append((path,None,False))
        else:
            data, executable = value
            require(type(executable) is bool,"Invalid executable flag")
            pending.append((path,b64decode(data,validate=True),executable))
    for path,data,executable in pending:
        if data is None:
            path.unlink()
        else:
            path.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as stream:
                stream.write(data)
            os.chmod(stream.name,0o755 if executable else 0o644)
            os.replace(stream.name,path)


def checkout(root, include_new=False):
    args = ["git","ls-files","--cached","-z"]
    if include_new:
        args.extend(["--others","--exclude-standard"])
    names = subprocess.check_output(args,cwd=root).decode().split("\0")
    return files(root,[n for n in names if n and Path(n).parts[0]!=".project" and
                       (not include_new or os.path.lexists(root/n))])


def remaining(lease):
    return (datetime.fromisoformat(lease["expires"])-datetime.now(timezone.utc)).total_seconds()


def execute_worker(request, config, state):
    lease = request["lease"]
    token = lease["id"]
    require(request["version"]==1 and re.fullmatch("[0-9a-f]{20}",token),"Invalid remote lease")
    require(config["node"]==lease["node"] and type(lease["slot"]) is int
            and 0<=lease["slot"]<config["slots"],"Wrong worker or slot")
    ids = device_ids(lease["devices"])
    require(set(ids)<=set(device_ids(config.get("devices",[]))),"Unlisted device")
    command = config["command"]
    require(isinstance(command,list) and command and all(isinstance(a,str) for a in command)
            and Path(command[0]).is_absolute(),"Configure an absolute worker command")
    require(remaining(lease)>0,"Expired lease")
    state.mkdir(mode=0o700,parents=True,exist_ok=True)
    with ExitStack() as stack:
        for key in ["slot-"+str(lease["slot"])]+["device-"+i for i in sorted(ids)]:
            handle = stack.enter_context((state/key).open("a"))
            fcntl.flock(handle,fcntl.LOCK_EX|fcntl.LOCK_NB)
        # A disconnected caller cannot repeat a possibly side-effecting job.
        with (state/token).open("x") as marker:
            marker.write(lease["expires"])
        folder = Path(stack.enter_context(tempfile.TemporaryDirectory())).resolve()
        root = folder/"workspace"
        root.mkdir()
        install(root,request["files"])
        subprocess.run(["git","init","-q"],cwd=root,check=True)
        subprocess.run(["git","add","--force","--all"],cwd=root,check=True)
        env = {k:os.environ[k] for k in ("PATH","LANG","TMPDIR") if k in os.environ}
        visible = ",".join(ids)
        env.update(HOME=str(folder),CUDA_VISIBLE_DEVICES=visible,ROCR_VISIBLE_DEVICES=visible,
                   ASCEND_RT_VISIBLE_DEVICES=visible,INFRAFRONTIER_LEASE=token,
                   INFRAFRONTIER_TASK=json.dumps(request["assignment"]))
        timeout = min(remaining(lease),config.get("max_seconds",3600))
        require(timeout>0,"Expired lease")
        proc = subprocess.Popen(command,cwd=root,env=env,start_new_session=True,
                                stdin=subprocess.DEVNULL,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        try:
            code = proc.wait(timeout=timeout)
        finally:
            try:
                os.killpg(proc.pid,signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
        require(code==0,"Remote job failed")
        after = checkout(root,True)
        before = request["files"]
        changes = {n:after.get(n) for n in before.keys()|after.keys() if after.get(n)!=before.get(n)}
        return dict(version=1,lease=lease,changes=changes)


def inventory(config):
    """Read NVIDIA inventory without accepting a command or transferring a workspace."""
    result = subprocess.run(["nvidia-smi","--query-gpu=index,uuid","--format=csv,noheader,nounits"],
                            capture_output=True,text=True,timeout=10,check=False)
    require(result.returncode==0,"GPU query failed")
    by_id = {}
    for line in result.stdout.splitlines():
        index,uuid = map(str.strip,line.split(","))
        require(index.isdecimal() and re.fullmatch(r"GPU-[0-9a-fA-F-]+",uuid)
                and index not in by_id and uuid not in by_id,"Invalid GPU inventory")
        by_id[index] = by_id[uuid] = uuid
    devices = device_ids(config["devices"])
    require(devices and all(key in by_id for key in devices),"Configured GPU missing")
    require(len({by_id[key] for key in devices})==len(devices),"Duplicate physical GPU")
    return dict(version=1,node=config["node"],slots=config["slots"],devices=devices)


def ssh_command(host):
    return ["ssh","-T","-oBatchMode=yes","-oStrictHostKeyChecking=yes","-oForwardAgent=no",
            "-oClearAllForwardings=yes","-oConnectTimeout=15",host,"infrafrontier","remote-worker"]


def probe(host,node,expected):
    result = subprocess.run(ssh_command(host)+["inventory"],stdin=subprocess.DEVNULL,
                            capture_output=True,text=True,timeout=30)
    require(result.returncode==0,"Remote GPU query failed")
    report = json.loads(result.stdout)
    require(report["version"]==1 and report["node"]==node and report["slots"]==expected["slots"]
            and report["devices"] and device_ids(report["devices"])==expected.get("devices"),
            "Remote inventory differs from baseline")
    return dict(node=node,slots=report["slots"],devices=report["devices"],inventory="verified")


def serve(args=()):
    config = load(Path.home()/".config/infrafrontier/worker.yaml")
    if args==["inventory"]:
        print(json.dumps(inventory(config)))
        return
    require(not args,"Unexpected worker arguments")
    data = sys.stdin.buffer.read(2*LIMIT+1)
    require(len(data)<=2*LIMIT,"Oversized remote request")
    result = execute_worker(json.loads(data),config,Path.home()/".local/state/infrafrontier")
    print(json.dumps(result))


class SSH(Adapter):
    capabilities = ("remote","edits","accelerators")

    def preflight(self, options):
        require(shutil.which("ssh"),"Install the SSH client")
        hosts = options.get("hosts")
        require(isinstance(hosts,dict) and hosts and all(isinstance(h,str) and
                re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*",h) for h in hosts.values()),
                "Configure reviewed SSH aliases")

    def execute(self, context, options, emit):
        task = context.task
        lease = {k:task["lease"][k] for k in ("id","node","slot","devices","expires","input_commit")}
        host = options["hosts"][lease["node"]]
        emit("remote",node=lease["node"],slot=lease["slot"],devices=lease["devices"])
        assignment = dict(id=context.task_id,paths=task["paths"],prompt=context.prompt())
        payload = dict(version=1,lease=lease,assignment=assignment,files=checkout(context.workspace))
        cmd = ssh_command(host)
        with tempfile.TemporaryFile() as out:
            proc = subprocess.run(cmd,input=json.dumps(payload).encode(),stdout=out,stderr=subprocess.DEVNULL)
            if proc.returncode:
                return RuntimeResult("failed","remote exit "+str(proc.returncode)+"; confirm remote stop before recovery")
            require(out.tell()<=2*LIMIT,"Oversized remote response")
            out.seek(0)
            response = json.load(out)
        require(response["version"]==1 and response["lease"]==lease and remaining(lease)>0,"Stale remote reply")
        require(all(Path(path).parts and Path(path).parts[0] not in (".project",".git")
                    for path in response["changes"]), "Invalid returned paths")
        install(context.workspace,response["changes"],task["paths"])
        return RuntimeResult("completed",session=lease["id"])
